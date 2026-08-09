"""E-posta gönderimi — iki arka uç: SMTP ve Brevo (HTTPS API).

Kimlik bilgileri KODA YAZILMAZ; ortam değişkenlerinden okunur. Böylece depoya
şifre sızmaz ve aynı kod farklı sahalarda farklı hesaplarla çalışır.

NEDEN İKİ ARKA UÇ: bulut sağlayıcıları spam'i engellemek için giden SMTP
portlarını (25/465/587) kapatıyor — Render ücretsiz planda bunu yapıyor ve
gönderim '[Errno 101] Network is unreachable' ile düşüyor. Brevo arka ucu
e-postayı 443 üzerinden HTTPS ile gönderdiği için bu engele takılmaz.
Yerelde SMTP çalışmaya devam eder; hangisinin kullanılacağı otomatik seçilir.

SEÇİM: SENTINEL_BREVO_API_KEY tanımlıysa Brevo, değilse SMTP kullanılır.
SENTINEL_MAIL_BACKEND ile açıkça zorlanabilir ("brevo" / "smtp").

SMTP değişkenleri:
    SENTINEL_SMTP_HOST      örn. smtp.gmail.com
    SENTINEL_SMTP_PORT      varsayılan 587 (STARTTLS) — 465 ise SSL kullanılır
    SENTINEL_SMTP_USER      gönderen hesap
    SENTINEL_SMTP_PASSWORD  uygulama şifresi (Gmail'de "App Password")

Brevo değişkenleri:
    SENTINEL_BREVO_API_KEY  Brevo panelinden alınan API anahtarı (v3)
    SENTINEL_MAIL_FROM      Brevo'da DOĞRULANMIŞ gönderici adresi (zorunlu)

Ortak:
    SENTINEL_MAIL_FROM      görünen gönderen (SMTP'de yoksa SMTP_USER)
    SENTINEL_ADMIN_EMAIL    alıcı(lar), virgülle ayrılabilir

.env dosyası varsa (proje kökünde) otomatik okunur — harici bağımlılık yok.
Brevo arka ucu da yalnız stdlib kullanır (urllib), böylece servis bulutta
ek paket kurmadan çalışır.
"""
import base64
import json
import os
import smtplib
import ssl
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from email.message import EmailMessage
from email.utils import formataddr, formatdate, make_msgid
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
BREVO_ENDPOINT = "https://api.brevo.com/v3/smtp/email"


class MailError(RuntimeError):
    """Yapılandırma eksik ya da gönderim başarısız."""


def load_dotenv(path: Path | None = None) -> None:
    """.env dosyasını ortama yükler (zaten tanımlı değişkenlerin üstüne yazmaz)."""
    path = path or (ROOT / ".env")
    if not path.exists():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        key, value = key.strip(), value.strip().strip('"').strip("'")
        os.environ.setdefault(key, value)


@dataclass
class MailConfig:
    host: str
    port: int
    user: str
    password: str
    sender: str
    recipients: list[str] = field(default_factory=list)
    sender_name: str = "SENTINEL"

    @classmethod
    def from_env(cls, recipients: list[str] | None = None) -> "MailConfig":
        load_dotenv()
        host = os.environ.get("SENTINEL_SMTP_HOST", "").strip()
        user = os.environ.get("SENTINEL_SMTP_USER", "").strip()
        password = os.environ.get("SENTINEL_SMTP_PASSWORD", "").strip()
        sender = os.environ.get("SENTINEL_MAIL_FROM", user).strip()
        to = recipients or [
            a.strip() for a in
            os.environ.get("SENTINEL_ADMIN_EMAIL", "").split(",") if a.strip()
        ]
        missing = [name for name, val in
                   (("SENTINEL_SMTP_HOST", host), ("SENTINEL_SMTP_USER", user),
                    ("SENTINEL_SMTP_PASSWORD", password)) if not val]
        if missing:
            raise MailError(
                "Eksik ortam değişkeni: " + ", ".join(missing) +
                "\n.env dosyası oluşturun (örnek: .env.example) veya değişkenleri "
                "ortama tanımlayın. Kuru çalışma için --dry-run kullanın.")
        if not to:
            raise MailError(
                "Alıcı yok: SENTINEL_ADMIN_EMAIL tanımlayın ya da --to ile verin.")
        return cls(host=host, port=int(os.environ.get("SENTINEL_SMTP_PORT", "587")),
                   user=user, password=password, sender=sender, recipients=to)


@dataclass
class BrevoConfig:
    """Brevo (HTTPS API) arka ucu — bulutta SMTP portları kapalıyken kullanılır."""
    api_key: str
    sender: str
    recipients: list[str] = field(default_factory=list)
    sender_name: str = "SENTINEL"

    @classmethod
    def from_env(cls, recipients: list[str] | None = None) -> "BrevoConfig":
        load_dotenv()
        key = os.environ.get("SENTINEL_BREVO_API_KEY", "").strip()
        sender = os.environ.get("SENTINEL_MAIL_FROM", "").strip()
        to = recipients or [
            a.strip() for a in
            os.environ.get("SENTINEL_ADMIN_EMAIL", "").split(",") if a.strip()
        ]
        missing = [n for n, v in (("SENTINEL_BREVO_API_KEY", key),
                                  ("SENTINEL_MAIL_FROM", sender)) if not v]
        if missing:
            raise MailError(
                "Eksik ortam değişkeni: " + ", ".join(missing) +
                "\nSENTINEL_MAIL_FROM, Brevo'da DOĞRULANMIŞ gönderici adresi "
                "olmalıdır; doğrulanmamış adresle Brevo gönderimi reddeder.")
        if not to:
            raise MailError(
                "Alıcı yok: SENTINEL_ADMIN_EMAIL tanımlayın ya da --to ile verin.")
        return cls(api_key=key, sender=sender, recipients=to)


def resolve_backend() -> str:
    """Hangi arka uç kullanılacak: 'brevo' ya da 'smtp'."""
    load_dotenv()
    forced = os.environ.get("SENTINEL_MAIL_BACKEND", "").strip().lower()
    if forced in ("brevo", "smtp"):
        return forced
    if forced:
        raise MailError(f"Bilinmeyen SENTINEL_MAIL_BACKEND: {forced!r} "
                        f"(geçerli: brevo, smtp)")
    return "brevo" if os.environ.get("SENTINEL_BREVO_API_KEY", "").strip() else "smtp"


def mail_configured() -> bool:
    """Seçili arka uç gönderime hazır mı? (sağlık ucu bunu bildirir)"""
    try:
        cfg_cls = BrevoConfig if resolve_backend() == "brevo" else MailConfig
        cfg_cls.from_env()
        return True
    except MailError:
        return False


def _send_via_brevo(cfg: BrevoConfig, subject: str, text: str, html: str,
                    attachments, timeout: float) -> dict:
    payload: dict = {
        "sender": {"name": cfg.sender_name, "email": cfg.sender},
        "to": [{"email": a} for a in cfg.recipients],
        "subject": subject,
        "textContent": text,
        "htmlContent": html,
    }
    if attachments:
        payload["attachment"] = [
            {"name": name, "content": base64.b64encode(data).decode("ascii")}
            for name, data, _subtype in attachments
        ]
    req = urllib.request.Request(
        BREVO_ENDPOINT,
        data=json.dumps(payload).encode("utf-8"),
        headers={"api-key": cfg.api_key, "content-type": "application/json",
                 "accept": "application/json"},
        method="POST")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            body = json.loads(r.read() or b"{}")
    except urllib.error.HTTPError as e:
        # Brevo hatayı gövdede açıklar (ör. gönderici doğrulanmamış, kota
        # dolmuş, anahtar geçersiz) — bunu yutmak teşhisi imkânsız kılardı.
        detail = ""
        try:
            detail = e.read().decode("utf-8", "replace")[:400]
        except Exception:  # noqa: BLE001
            pass
        raise MailError(f"Brevo gönderimi reddetti (HTTP {e.code}): {detail}") from e
    except (urllib.error.URLError, OSError) as e:
        raise MailError(f"Brevo'ya ulaşılamadı: {e}") from e
    return {"sent": True, "dry_run": False, "recipients": cfg.recipients,
            "subject": subject, "bytes": len(html.encode("utf-8")),
            "backend": "brevo", "message_id": body.get("messageId")}


def build_message(cfg: MailConfig, subject: str, text: str, html: str,
                  attachments: list[tuple[str, bytes, str]] | None = None
                  ) -> EmailMessage:
    """Düz metin + HTML alternatifli ileti kurar (attachments: ad, veri, mime alt tipi)."""
    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = formataddr((cfg.sender_name, cfg.sender))
    msg["To"] = ", ".join(cfg.recipients)
    msg["Date"] = formatdate(localtime=True)
    msg["Message-ID"] = make_msgid(domain="sentinel.local")
    msg["Auto-Submitted"] = "auto-generated"  # otomatik yanıt döngüsünü keser
    msg.set_content(text)
    msg.add_alternative(html, subtype="html")
    for name, data, subtype in (attachments or []):
        msg.add_attachment(data, maintype="application", subtype=subtype,
                           filename=name)
    return msg


def send_mail(subject: str, text: str, html: str,
              recipients: list[str] | None = None,
              attachments: list[tuple[str, bytes, str]] | None = None,
              dry_run: bool = False, timeout: float = 20.0) -> dict:
    """E-postayı gönderir. dry_run=True ise bağlanmaz, yalnızca iletiyi döndürür."""
    if dry_run:
        to = recipients or [
            a.strip() for a in
            os.environ.get("SENTINEL_ADMIN_EMAIL", "admin@example.com").split(",")
            if a.strip()] or ["admin@example.com"]
        return {"sent": False, "dry_run": True, "recipients": to,
                "subject": subject, "bytes": len(html.encode("utf-8"))}

    if resolve_backend() == "brevo":
        return _send_via_brevo(BrevoConfig.from_env(recipients), subject, text,
                               html, attachments, timeout)

    cfg = MailConfig.from_env(recipients)
    msg = build_message(cfg, subject, text, html, attachments)
    context = ssl.create_default_context()
    try:
        if cfg.port == 465:
            with smtplib.SMTP_SSL(cfg.host, cfg.port, timeout=timeout,
                                  context=context) as s:
                s.login(cfg.user, cfg.password)
                s.send_message(msg)
        else:
            with smtplib.SMTP(cfg.host, cfg.port, timeout=timeout) as s:
                s.ehlo()
                s.starttls(context=context)
                s.ehlo()
                s.login(cfg.user, cfg.password)
                s.send_message(msg)
    except smtplib.SMTPAuthenticationError as e:
        raise MailError(
            "SMTP kimlik doğrulama başarısız. Gmail kullanıyorsanız normal hesap "
            "şifresi değil, 'Uygulama Şifresi' (App Password) gerekir.\n"
            f"{e}") from e
    except (smtplib.SMTPException, OSError) as e:
        raise MailError(f"E-posta gönderilemedi: {e}") from e
    return {"sent": True, "dry_run": False, "recipients": cfg.recipients,
            "subject": subject, "bytes": len(html.encode("utf-8")),
            "backend": "smtp"}
