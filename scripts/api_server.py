"""SENTINEL operatör servisi — panelden gelen rapor taleplerini karşılar.

Statik site (Netlify) e-posta gönderemez; gönderim sahada çalışan bu servisin
işidir. Fabrikada laptop ya da Raspberry Pi üzerinde koşar, operatör panelindeki
"Durum raporu gönder" düğmesi buraya POST eder.

Uçlar:
    GET  /api/health          servis ayakta mı, e-posta yapılandırılmış mı
    POST /api/status-report   raporu üretir ve admine e-posta atar
         gövde (opsiyonel): {"topology":"ieee33","index":0,
                             "requested_by":"operatör","dry_run":false}

İki mod:
    HAFİF — deploy/report_payload.json varsa teşhis oradan okunur; servis
            yalnız Python stdlib ile çalışır (torch/pandapower GEREKMEZ).
            Buluta çıkan sürüm budur. Yükü üretmek için:
                python scripts/export_report_payload.py
    CANLI — yük dosyası yoksa model ve senaryolar yüklenir (torch gerekir).

Rapor her iki modda da AYNI çıkar: make_report zaten sabit senaryo (index=2)
ve deterministik model kullanıyordu.

Kullanım:
    python scripts/api_server.py                 # http://127.0.0.1:8600
    python scripts/api_server.py --port 9000
    python scripts/api_server.py --host 0.0.0.0  # ağa aç; onay bağlantısı
                                                 # makinenin LAN adresini kullanır
    python scripts/api_server.py --dry-run       # hiçbir e-posta gitmez

Bulut (Render vb.):
    başlangıç komutu : python scripts/api_server.py --host 0.0.0.0
                       (port PORT ortam değişkeninden okunur)
    ortam değişkenleri: SMTP bilgileri + SENTINEL_PUBLIC_URL=https://<adres>
                       (onay bağlantıları bu tabana kurulur)

Not: Kimlik doğrulama yoktur; yalnızca güvenilen yerel ağda çalıştırın.
--host 0.0.0.0 verildiğinde servis ağdaki herkese açılır.
"""
import argparse
import json
import os
import sys
import threading
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))

# Yalnız hafif bağımlılıklar modül düzeyinde: sentinel.config saf dataclass,
# sentinel.notify tamamen stdlib (smtplib/secrets). torch, pandapower ve model
# kodu YALNIZ canlı teşhis modunda, tembel olarak yüklenir — böylece servis
# bulutta (Render vb.) 2 GB'lık CUDA torch indirmeden ayağa kalkar.
from sentinel.config import OUT_DIR
from sentinel.notify import (ApprovalError, MailError, build_approval_mail,
                             build_status_report, create_request, decide,
                             decision_page, purge_expired, send_mail, stats)
from sentinel.notify.mailer import mail_configured, resolve_backend

GRID_LABEL = {"ieee33": "IEEE 33-bus · ana fider",
              "cigre_mv": "CIGRE MV · görülmemiş topoloji"}

# Önceden üretilmiş teşhis yükü (scripts/export_report_payload.py).
# Varsa servis CANLI MODELE HİÇ İHTİYAÇ DUYMAZ: rapor zaten sabit bir
# senaryodan üretiliyordu (make_report'a index=2 sabit geçiliyor ve model
# deterministik), yani canlı hesaplamak aynı çıktıyı pahalıya mal ediyordu.
PAYLOAD_PATH = Path(os.environ.get(
    "SENTINEL_REPORT_PAYLOAD",
    Path(__file__).resolve().parent.parent / "deploy" / "report_payload.json"))

_state: dict = {}
_lock = threading.Lock()


def log(msg: str):
    line = f"[{datetime.now():%H:%M:%S}] {msg}"
    try:
        print(line, flush=True)
    except UnicodeEncodeError:
        enc = sys.stdout.encoding or "ascii"
        print(line.encode(enc, "replace").decode(enc), flush=True)


def warm_up():
    """Rapor kaynağını hazırlar.

    İki mod var:
      HAFİF  — önceden üretilmiş teşhis yükü okunur (stdlib yeter). Buluta
               deploy edilen sürüm budur.
      CANLI  — model ve senaryolar yüklenir; torch/pandapower gerekir.
    """
    if PAYLOAD_PATH.exists():
        _state["payload"] = json.loads(PAYLOAD_PATH.read_text(encoding="utf-8"))
        eksik = [t for t in GRID_LABEL if t not in _state["payload"]]
        if eksik:
            raise SystemExit(f"{PAYLOAD_PATH.name} eksik topoloji içeriyor: {eksik}")
        log(f"HAFİF mod — teşhis yükü: {PAYLOAD_PATH} "
            f"({', '.join(_state['payload'])}). torch yüklenmedi.")
        return

    # ---- canlı mod: ağır bağımlılıklar yalnızca burada ----
    log("Teşhis yükü yok — CANLI mod (torch + pandapower yükleniyor)…")
    try:
        import torch

        from sentinel.config import DATA_DIR, ModelConfig
        from sentinel.sim.networks import load_grid
        from sentinel.sim.scenarios import silence_solver_noise
        from sentinel.topofault.model import TopoFault
    except ImportError as e:
        raise SystemExit(
            f"Canlı mod için ağır bağımlılıklar gerekli ({e}).\n"
            f"Hafif mod için önce şunu çalıştırın:\n"
            f"  python scripts/export_report_payload.py") from e

    silence_solver_noise()
    path = OUT_DIR / "models" / "topofault_full.pt"
    if not path.exists():
        raise SystemExit(f"Model bulunamadı: {path}\n"
                         "Önce 'python scripts/run_pipeline.py' ile eğitin.")
    cache = DATA_DIR / "processed.pt"
    if not cache.exists():
        raise SystemExit(f"Senaryo önbelleği yok: {cache}")
    model = TopoFault(ModelConfig())
    model.load_state_dict(torch.load(path, weights_only=True))
    model.eval()
    _state["model"] = model
    _state["scen"] = torch.load(cache, weights_only=False)["scen"]
    _state["grids"] = {k: load_grid(k) for k in GRID_LABEL}
    log(f"Model ve {sum(len(v) for v in _state['scen'].values())} senaryo yüklendi.")


def lan_ip() -> str:
    """Makinenin ağdaki gerçek IPv4 adresi.

    Onay bağlantısı admin'in TELEFONUNDAN açılabilmelidir; 127.0.0.1 orada
    çalışmaz. Elle IP yazmak da hataya açıktır (yanlış adres = ulaşılamayan
    bağlantı). Dışarı bir UDP soketi 'bağlayıp' yerel ucuna bakmak, paket
    göndermeden doğru arayüzün adresini verir.
    """
    import socket
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("8.8.8.8", 80))   # paket gitmez; yalnızca yönlendirme seçilir
        return s.getsockname()[0]
    except OSError:
        return "127.0.0.1"
    finally:
        s.close()


# mail_configured() ve resolve_backend() mailer'dan gelir: hangi arka ucun
# (SMTP / Brevo) hazır olduğunu bilen tek yer orası olsun.


def _backend() -> str:
    """Sağlık ucunda gösterilecek arka uç adı; yapılandırma bozuksa çökmez."""
    try:
        return resolve_backend()
    except MailError as e:
        return f"gecersiz ({e})"


def make_report(topology: str, index: int, requested_by: str):
    """Durum raporunu kurar. Hafif modda teşhis önceden hesaplanmıştır;
    biçimlendirme (ve talep edenin adı) her seferinde yeniden üretilir."""
    if "payload" in _state:
        entry = _state["payload"][topology]
        return build_status_report(entry["diag"], GRID_LABEL[topology],
                                   requested_by=requested_by,
                                   node_labels=entry["node_labels"])

    from sentinel.data.dataset import build_dataset
    from sentinel.demo_protocol import display_node_label

    from led_bridge import diagnose

    grid = _state["grids"][topology]
    split = "unseen" if topology == "cigre_mv" else "test"
    pool = [s for s in _state["scen"][split] if s.y_type > 0] or _state["scen"][split]
    sc = pool[index % len(pool)]
    samples, _ = build_dataset([sc], grid)
    diag = diagnose(_state["model"], samples[0], grid, topology)
    labels = [display_node_label(grid, i) for i in range(len(grid.net.bus))]
    return build_status_report(diag, GRID_LABEL[topology],
                               requested_by=requested_by, node_labels=labels)


class Handler(BaseHTTPRequestHandler):
    server_version = "SENTINEL/1.0"
    dry_run = False
    public_url = "http://127.0.0.1:8600"  # onay bağlantılarının tabanı

    def _cors(self):
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")

    def _json(self, code: int, payload: dict):
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self._cors()
        self.end_headers()
        self.wfile.write(body)

    def _html(self, code: int, page: str):
        body = page.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_OPTIONS(self):
        self.send_response(204)
        self._cors()
        self.end_headers()

    def do_GET(self):
        parsed = urlparse(self.path)
        route = parsed.path.rstrip("/")

        if route in ("/api/health", "/api"):
            # public_url ve mod da bildirilir: yanlış yapılandırma (onay
            # bağlantısının iç adrese kurulması) ancak e-posta gönderilince
            # fark ediliyordu; artık tek bir GET ile görülüyor.
            self._json(200, {"ok": True, "service": "sentinel",
                             "mail_configured": mail_configured(),
                             "mail_backend": _backend(),
                             "dry_run": self.dry_run,
                             "public_url": self.public_url,
                             "public_url_ok": self.public_url.startswith("https://"),
                             "mode": "hafif" if "payload" in _state else "canli",
                             "approvals": stats(),
                             "topologies": list(GRID_LABEL)})
            return

        if route in ("/api/approve", "/api/reject"):
            self._handle_decision(route == "/api/approve",
                                  parse_qs(parsed.query).get("token", [""])[0])
            return

        self._json(404, {"ok": False, "error": "bilinmeyen uç"})

    def _handle_decision(self, approve: bool, token: str):
        """Admin'in karar bağlantısı. Yanıt tarayıcıda okunacağı için HTML'dir."""
        try:
            req = decide(token, approve)
        except ApprovalError as e:
            self._html(400, decision_page("İşlem yapılamadı", str(e), "err"))
            return

        if not approve:
            log(f"REDDEDİLDİ · {req.email}")
            self._html(200, decision_page(
                "Talep reddedildi",
                f"{req.email} adresine hiçbir rapor gönderilmedi.", "warn"))
            return

        # onaylandı → raporu üret ve TALEP EDENE gönder
        with _lock:
            try:
                report = make_report(req.topology, 2,
                                     f"{req.name or req.email} (onaylı talep)")
            except Exception as e:  # noqa: BLE001
                log(f"Rapor üretilemedi: {e}")
                self._html(500, decision_page(
                    "Rapor üretilemedi", f"Onay kaydedildi ama rapor hazırlanamadı: {e}",
                    "err"))
                return
        try:
            res = send_mail(report.subject, report.text, report.html,
                            recipients=[req.email], dry_run=self.dry_run)
        except MailError as e:
            log(f"Gönderilemedi: {e}")
            self._html(502, decision_page(
                "E-posta gönderilemedi", str(e), "err"))
            return

        log(f"{'[KURU] ' if res['dry_run'] else ''}ONAYLANDI · rapor → {req.email}")
        self._html(200, decision_page(
            "Onaylandı, rapor gönderildi",
            (f"Kuru çalışma: gerçek e-posta gönderilmedi ({req.email})."
             if res["dry_run"] else
             f"Şebeke durum raporu {req.email} adresine gönderildi.")))

    def do_POST(self):
        route = urlparse(self.path).path.rstrip("/")
        if route == "/api/request-report":
            self._handle_request_report()
            return
        if route != "/api/status-report":
            self._json(404, {"ok": False, "error": "bilinmeyen uç"})
            return
        try:
            length = int(self.headers.get("Content-Length") or 0)
            raw = self.rfile.read(length) if length else b"{}"
            req = json.loads(raw or b"{}")
        except (ValueError, json.JSONDecodeError):
            self._json(400, {"ok": False, "error": "geçersiz JSON"})
            return

        topology = str(req.get("topology", "ieee33"))
        if topology not in GRID_LABEL:
            self._json(400, {"ok": False, "error": f"bilinmeyen topoloji: {topology}"})
            return
        try:
            index = int(req.get("index", 0))
        except (TypeError, ValueError):
            index = 0
        requested_by = str(req.get("requested_by") or "operatör paneli")[:80]
        dry = bool(req.get("dry_run")) or self.dry_run

        with _lock:  # model çıkarımı iş parçacığı güvenli değil
            try:
                report = make_report(topology, index, requested_by)
            except Exception as e:  # noqa: BLE001 — panele anlamlı hata dönmeli
                log(f"Rapor üretilemedi: {e}")
                self._json(500, {"ok": False, "error": f"rapor üretilemedi: {e}"})
                return

        try:
            res = send_mail(report.subject, report.text, report.html, dry_run=dry)
        except MailError as e:
            log(f"E-posta hatası: {e}")
            self._json(502, {"ok": False, "error": str(e), "status": report.status,
                             "subject": report.subject})
            return

        log(f"{'[KURU] ' if dry else ''}{report.status.upper()} · "
            f"{report.subject} → {', '.join(res['recipients'])}")
        self._json(200, {"ok": True, "sent": res["sent"], "dry_run": res["dry_run"],
                         "recipients": res["recipients"], "subject": report.subject,
                         "status": report.status, "summary": report.payload})

    def _handle_request_report(self):
        """Ziyaretçi talebi: rapor GÖNDERİLMEZ, admin'e onay bağlantısı gider."""
        try:
            length = int(self.headers.get("Content-Length") or 0)
            if length > 4096:
                self._json(413, {"ok": False, "error": "istek çok büyük"})
                return
            req_body = json.loads(self.rfile.read(length) or b"{}")
        except (ValueError, json.JSONDecodeError):
            self._json(400, {"ok": False, "error": "geçersiz JSON"})
            return

        topology = str(req_body.get("topology", "ieee33"))
        if topology not in GRID_LABEL:
            topology = "ieee33"
        try:
            approval = create_request(
                email=str(req_body.get("email", "")),
                name=str(req_body.get("name", "")),
                topology=topology)
        except ApprovalError as e:
            self._json(400, {"ok": False, "error": str(e)})
            return

        subject, text, html_body = build_approval_mail(
            approval, self.public_url, GRID_LABEL[topology])
        try:
            # Onay isteği YALNIZCA admine gider (.env: SENTINEL_ADMIN_EMAIL)
            res = send_mail(subject, text, html_body, dry_run=self.dry_run)
        except MailError as e:
            log(f"Onay maili gönderilemedi: {e}")
            self._json(502, {"ok": False, "error": str(e)})
            return

        log(f"{'[KURU] ' if res['dry_run'] else ''}ONAY BEKLİYOR · "
            f"{approval.email} → admin ({', '.join(res['recipients'])})")
        # Jeton yanıtta DÖNMEZ: onay yalnızca admin'in gelen kutusundan verilir.
        self._json(200, {"ok": True, "pending": True, "dry_run": res["dry_run"],
                         "email": approval.email,
                         "expires_at": approval.expires_at})

    def log_message(self, *_args):
        pass  # varsayılan gürültülü erişim günlüğünü kapat


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--host", default="127.0.0.1")
    # Bulut sağlayıcıları (Render, Fly, Heroku…) dinlenecek portu PORT ortam
    # değişkeniyle bildirir; verilmezse yerel varsayılan kullanılır.
    ap.add_argument("--port", type=int,
                    default=int(os.environ.get("PORT") or 8600))
    ap.add_argument("--dry-run", action="store_true",
                    help="gelen taleplerde e-posta gönderme")
    ap.add_argument("--public-url", default="",
                    help="onay bağlantılarının tabanı; verilmezse --host 0.0.0.0 "
                         "ile makinenin LAN adresi otomatik bulunur")
    args = ap.parse_args()

    warm_up()
    Handler.dry_run = args.dry_run
    # Öncelik: --public-url > .env > otomatik. Servis ağa açıksa (0.0.0.0)
    # bağlantı gerçek LAN adresiyle kurulur ki admin telefondan da açabilsin.
    auto_host = lan_ip() if args.host == "0.0.0.0" else args.host
    Handler.public_url = (args.public_url.rstrip("/") or
                          os.environ.get("SENTINEL_PUBLIC_URL", "").rstrip("/") or
                          f"http://{auto_host}:{args.port}")
    cleaned = purge_expired()
    if cleaned:
        log(f"{cleaned} süresi dolmuş talep temizlendi.")
    if not args.dry_run and not mail_configured():
        log("UYARI: e-posta yapılandırılmamış (.env eksik). Talepler hata dönecek; "
            "denemek için --dry-run kullanın.")
    if args.host == "0.0.0.0":
        log("UYARI: servis yerel ağa açık ve kimlik doğrulaması yok.")

    srv = ThreadingHTTPServer((args.host, args.port), Handler)
    log(f"SENTINEL operatör servisi hazır → http://{args.host}:{args.port}/api/health"
        + ("  [KURU ÇALIŞMA]" if args.dry_run else ""))
    log(f"Onay bağlantısı tabanı: {Handler.public_url}")
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        log("kapatılıyor…")
        srv.shutdown()


if __name__ == "__main__":
    main()
