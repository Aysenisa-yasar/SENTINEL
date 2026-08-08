"""SMTP e-posta gönderimi.

Kimlik bilgileri KODA YAZILMAZ; ortam değişkenlerinden okunur. Böylece depoya
şifre sızmaz ve aynı kod farklı sahalarda farklı hesaplarla çalışır.

Gerekli ortam değişkenleri:
    SENTINEL_SMTP_HOST      örn. smtp.gmail.com
    SENTINEL_SMTP_PORT      varsayılan 587 (STARTTLS) — 465 ise SSL kullanılır
    SENTINEL_SMTP_USER      gönderen hesap
    SENTINEL_SMTP_PASSWORD  uygulama şifresi (Gmail'de "App Password")
    SENTINEL_MAIL_FROM      görünen gönderen (yoksa SMTP_USER)
    SENTINEL_ADMIN_EMAIL    alıcı(lar), virgülle ayrılabilir

.env dosyası varsa (proje kökünde) otomatik okunur — harici bağımlılık yok.
"""
import os
import smtplib
import ssl
from dataclasses import dataclass, field
from email.message import EmailMessage
from email.utils import formataddr, formatdate, make_msgid
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent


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
            "subject": subject, "bytes": len(html.encode("utf-8"))}
