"""Onaylı rapor gönderimi — talep, admin onayı, tek kullanımlık jeton.

Akış:
    1. Ziyaretçi e-postasını girer            → POST /api/request-report
    2. Admin'e onay bağlantıları gider        (ONAYLA / REDDET)
    3. Admin onaylarsa rapor talep edene gider → GET /api/approve?token=...

Bu dosya jeton yaşam döngüsünü yönetir. Tasarım kararları:

* Jeton `secrets.token_urlsafe` ile üretilir — tahmin edilemez. Bağlantıyı
  bilen onaylayabildiği için jetonun gücü tek güvenlik sınırıdır.
* Jeton TEK KULLANIMLIKTIR ve süre doldurur (varsayılan 48 saat); onaylanan
  bağlantı ikinci kez çalışmaz.
* Talepler diske yazılır (outputs/approvals.json) — servis yeniden başlasa da
  bekleyen onaylar kaybolmaz.
* Aynı e-posta adresinden arka arkaya talep sınırlanır: rapor, admin'in
  gelen kutusunu doldurmak için kullanılamaz.

Dosya e-posta adresi içerdiği için depoya girmez (.gitignore).
"""
import json
import re
import secrets
import threading
from dataclasses import asdict, dataclass
from datetime import datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
STORE = ROOT / "outputs" / "approvals.json"

TOKEN_TTL_HOURS = 48
RATE_LIMIT_MINUTES = 10          # aynı adresten yeni talep için bekleme
MAX_PENDING_PER_EMAIL = 3
MAX_PENDING_TOTAL = 200          # sınırsız birikmeyi önler

# Pratik doğrulama: RFC 5322'nin tamamı değil ama yazım hatalarını ve
# enjeksiyon denemelerini (boşluk, satır sonu, virgül) eler.
EMAIL_RE = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")

_lock = threading.Lock()


class ApprovalError(RuntimeError):
    """Geçersiz talep ya da jeton."""


@dataclass
class ApprovalRequest:
    token: str
    email: str
    name: str
    topology: str
    created_at: str
    expires_at: str
    status: str = "pending"        # pending | approved | rejected | expired
    decided_at: str = ""
    note: str = ""

    def is_expired(self, now: datetime | None = None) -> bool:
        now = now or datetime.now()
        return now > datetime.fromisoformat(self.expires_at)


def valid_email(value: str) -> bool:
    value = (value or "").strip()
    return bool(value) and len(value) <= 254 and bool(EMAIL_RE.match(value))


def _load() -> dict:
    if not STORE.exists():
        return {}
    try:
        return json.loads(STORE.read_text(encoding="utf-8"))
    except (ValueError, OSError):
        return {}


def _save(data: dict) -> None:
    STORE.parent.mkdir(parents=True, exist_ok=True)
    tmp = STORE.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(STORE)  # yarım yazılmış dosya bırakmamak için atomik değiştirme


def create_request(email: str, name: str = "", topology: str = "ieee33",
                   now: datetime | None = None) -> ApprovalRequest:
    """Yeni onay talebi kaydeder ve jetonunu döndürür."""
    email = (email or "").strip()
    if not valid_email(email):
        raise ApprovalError("Geçerli bir e-posta adresi girin.")
    name = re.sub(r"[\r\n]", " ", (name or "").strip())[:80]
    now = now or datetime.now()

    with _lock:
        data = _load()
        pending = [r for r in data.values() if r.get("status") == "pending"]
        if len(pending) >= MAX_PENDING_TOTAL:
            raise ApprovalError("Bekleyen talep sınırına ulaşıldı. "
                                "Lütfen daha sonra tekrar deneyin.")
        mine = [r for r in pending if r.get("email", "").lower() == email.lower()]
        if len(mine) >= MAX_PENDING_PER_EMAIL:
            raise ApprovalError("Bu adres için zaten bekleyen talepler var. "
                                "Onaylanmasını bekleyin.")
        for r in mine:
            created = datetime.fromisoformat(r["created_at"])
            if now - created < timedelta(minutes=RATE_LIMIT_MINUTES):
                raise ApprovalError(
                    f"Çok sık talep. {RATE_LIMIT_MINUTES} dakika sonra "
                    "tekrar deneyin.")

        req = ApprovalRequest(
            token=secrets.token_urlsafe(32),
            email=email, name=name, topology=topology,
            created_at=now.isoformat(timespec="seconds"),
            expires_at=(now + timedelta(hours=TOKEN_TTL_HOURS)).isoformat(
                timespec="seconds"))
        data[req.token] = asdict(req)
        _save(data)
    return req


def get_request(token: str) -> ApprovalRequest:
    data = _load()
    raw = data.get((token or "").strip())
    if not raw:
        raise ApprovalError("Bağlantı geçersiz ya da daha önce kullanılmış.")
    return ApprovalRequest(**raw)


def decide(token: str, approve: bool, now: datetime | None = None
           ) -> ApprovalRequest:
    """Jetonu onaylar/reddeder. Tek kullanımlıktır: ikinci çağrı hata verir."""
    now = now or datetime.now()
    with _lock:
        data = _load()
        raw = data.get((token or "").strip())
        if not raw:
            raise ApprovalError("Bağlantı geçersiz ya da daha önce kullanılmış.")
        req = ApprovalRequest(**raw)
        if req.status != "pending":
            raise ApprovalError(
                f"Bu talep zaten işlenmiş ({req.status}). Bağlantı tek kullanımlıktır.")
        if req.is_expired(now):
            req.status = "expired"
            data[req.token] = asdict(req)
            _save(data)
            raise ApprovalError("Onay süresi dolmuş. Talep sahibinden yenilemesini "
                                "isteyin.")
        req.status = "approved" if approve else "rejected"
        req.decided_at = now.isoformat(timespec="seconds")
        data[req.token] = asdict(req)
        _save(data)
    return req


def purge_expired(now: datetime | None = None) -> int:
    """Süresi dolmuş bekleyen talepleri işaretler; temizlenen sayısını döndürür."""
    now = now or datetime.now()
    with _lock:
        data = _load()
        n = 0
        for token, raw in data.items():
            if raw.get("status") == "pending":
                req = ApprovalRequest(**raw)
                if req.is_expired(now):
                    req.status = "expired"
                    data[token] = asdict(req)
                    n += 1
        if n:
            _save(data)
    return n


def stats() -> dict:
    data = _load()
    out = {"pending": 0, "approved": 0, "rejected": 0, "expired": 0}
    for raw in data.values():
        out[raw.get("status", "pending")] = out.get(raw.get("status", "pending"), 0) + 1
    return out
