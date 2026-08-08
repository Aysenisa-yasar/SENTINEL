"""Admine giden onay isteği e-postası ve karar sonrası bilgi sayfaları."""
import html as _html

from .approvals import ApprovalRequest


def build_approval_mail(req: ApprovalRequest, base_url: str,
                        grid_label: str) -> tuple[str, str, str]:
    """(konu, düz metin, html) — iki tıklanabilir karar bağlantısı içerir."""
    esc = _html.escape
    approve = f"{base_url}/api/approve?token={req.token}"
    reject = f"{base_url}/api/reject?token={req.token}"
    who = f"{req.name} <{req.email}>" if req.name else req.email
    created = req.created_at.replace("T", " ")

    subject = f"[SENTINEL] Rapor talebi onayı bekliyor — {req.email}"

    text = "\n".join([
        "SENTINEL — RAPOR TALEBİ ONAYI",
        "=" * 46,
        f"Talep eden : {who}",
        f"Şebeke     : {grid_label}",
        f"Zaman      : {created}",
        "",
        "Bu kişi şebeke durum raporu istedi. Onaylarsanız rapor DOĞRUDAN",
        "bu adrese gönderilir; onaylamazsanız hiçbir şey gönderilmez.",
        "",
        f"ONAYLA : {approve}",
        f"REDDET : {reject}",
        "",
        "Bağlantılar tek kullanımlıktır ve 48 saat sonra geçersiz olur.",
        "Bu talebi siz beklemiyorsanız reddedin.",
    ])

    html_doc = f"""<!doctype html>
<html lang="tr"><head><meta charset="utf-8"></head>
<body style="margin:0;background:#f2f5f9;padding:24px;
 font-family:-apple-system,Segoe UI,Roboto,Helvetica,Arial,sans-serif">
<div style="max-width:560px;margin:0 auto;background:#fff;border-radius:12px;
 overflow:hidden;box-shadow:0 2px 12px rgba(20,40,70,.08)">
  <div style="background:#0d223c;padding:18px 24px">
    <div style="color:#7fe3c4;font-size:11px;letter-spacing:2px">SENTINEL</div>
    <div style="color:#fff;font-size:18px;font-weight:700;margin-top:2px">
      Rapor talebi onayınızı bekliyor</div>
  </div>

  <div style="padding:20px 24px 4px">
    <table style="border-collapse:collapse;width:100%">
      <tr><td style="padding:6px 12px 6px 0;color:#42597a;font-size:13px">Talep eden</td>
          <td style="padding:6px 0;font-size:14px;color:#0d223c"><b>{esc(who)}</b></td></tr>
      <tr><td style="padding:6px 12px 6px 0;color:#42597a;font-size:13px">Şebeke</td>
          <td style="padding:6px 0;font-size:14px;color:#0d223c">{esc(grid_label)}</td></tr>
      <tr><td style="padding:6px 12px 6px 0;color:#42597a;font-size:13px">Zaman</td>
          <td style="padding:6px 0;font-size:14px;color:#0d223c">{esc(created)}</td></tr>
    </table>
  </div>

  <div style="padding:12px 24px 4px">
    <p style="margin:0;font-size:13.5px;color:#42597a;line-height:1.6">
      Onaylarsanız şebeke durum raporu <b>doğrudan bu adrese</b> gönderilir.
      Onaylamazsanız hiçbir şey gönderilmez.
    </p>
  </div>

  <div style="padding:18px 24px 8px">
    <a href="{approve}" style="display:inline-block;padding:12px 26px;
     background:#0a9e73;color:#fff;text-decoration:none;border-radius:8px;
     font-weight:700;font-size:14px">Onayla ve gönder</a>
    <a href="{reject}" style="display:inline-block;margin-left:10px;padding:12px 22px;
     background:#fff;color:#42597a;text-decoration:none;border-radius:8px;
     font-weight:600;font-size:14px;border:1px solid #d3dfee">Reddet</a>
  </div>

  <div style="padding:14px 24px 20px">
    <p style="margin:0;font-size:11.5px;color:#7089a6;line-height:1.6">
      Bağlantılar <b>tek kullanımlıktır</b> ve 48 saat sonra geçersiz olur.
      Bu talebi beklemiyorsanız reddedin — bağlantıyı başkasıyla paylaşmayın.
    </p>
  </div>
</div></body></html>"""
    return subject, text, html_doc


def decision_page(title: str, message: str, tone: str = "ok") -> str:
    """Admin karar bağlantısına tıkladığında tarayıcıda görünen sayfa."""
    color = {"ok": "#0a9e73", "warn": "#c98a12", "err": "#e14a2b"}[tone]
    esc = _html.escape
    return f"""<!doctype html>
<html lang="tr"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>SENTINEL — {esc(title)}</title></head>
<body style="margin:0;background:#0d1520;min-height:100vh;display:flex;
 align-items:center;justify-content:center;padding:24px;
 font-family:-apple-system,Segoe UI,Roboto,Helvetica,Arial,sans-serif">
<div style="max-width:460px;background:#fff;border-radius:14px;padding:32px;
 text-align:center;box-shadow:0 8px 40px rgba(0,0,0,.3)">
  <div style="color:#7089a6;font-size:11px;letter-spacing:2.5px">SENTINEL</div>
  <h1 style="margin:14px 0 10px;font-size:21px;color:{color}">{esc(title)}</h1>
  <p style="margin:0;font-size:14.5px;color:#42597a;line-height:1.65">{esc(message)}</p>
  <p style="margin:22px 0 0;font-size:11.5px;color:#9aa7b8">
    Bu sekmeyi kapatabilirsiniz.</p>
</div></body></html>"""
