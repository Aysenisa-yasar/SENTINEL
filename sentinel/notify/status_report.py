"""Şebeke durum raporu — teşhis çıktısını yöneticinin okuyabileceği hâle getirir.

Rapor iki soruya cevap verir:
  1. Şu an şebekede ne oluyor?  (arıza var mı, nerede, ne kadar eminiz)
  2. Bu sonuca ne kadar güvenilir?  (sensör kapsaması, belirsizlik, model KPI'ı)

İkincisi kritiktir: aynı model tam sensör kapsamasında görülmemiş bir şebekede
%81 tam isabet yaparken, %30 kapsamada %22'ye düşer. Rapor bu yüzden her zaman
kapsama oranını ve ona karşılık gelen beklenen doğruluğu birlikte gösterir —
yönetici, çıktının ne kadar bağlayıcı olduğunu görerek karar verir.
"""
import html as _html
import json
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
OUT_DIR = ROOT / "outputs"

SEVERITY_TR = {"ok": "SAĞLIKLI", "warn": "İZLEMEDE", "crit": "ARIZA"}
# report.json'daki kapsama kırılımından beklenen doğruluk (görülmemiş topoloji)
COVERAGE_FALLBACK = {"0.30": 0.222, "0.50": 0.217, "0.70": 0.417, "1.00": 0.810}


@dataclass
class StatusReport:
    subject: str
    text: str
    html: str
    status: str                      # "ok" | "warn" | "crit"
    payload: dict = field(default_factory=dict)


def _expected_accuracy(coverage: float) -> tuple[float, str]:
    """Kapsama oranına karşılık gelen ölçülmüş tam-isabet beklentisi."""
    table = COVERAGE_FALLBACK
    rep = OUT_DIR / "report.json"
    if rep.exists():
        try:
            data = json.loads(rep.read_text(encoding="utf-8"))
            bc = data["ablasyon"]["+ Sentetik artırım"]["unseen"]["by_coverage"]
            table = {k: v.get("loc_accuracy", 0.0) for k, v in bc.items()}
        except (KeyError, ValueError, OSError):
            pass
    key = min(table, key=lambda k: abs(float(k) - coverage))
    return table[key], key


def _fmt_pct(x: float) -> str:
    return f"%{x * 100:.1f}".replace(".", ",")


def build_status_report(diagnosis: dict, grid_label: str,
                        requested_by: str = "sistem",
                        now: datetime | None = None,
                        node_labels: list[str] | None = None) -> StatusReport:
    """diagnosis: led_bridge.diagnose() çıktısı (fault_node, confidence, ...).

    node_labels: yerel indeks → sahada okunan bara etiketi. Teşhis satırı
    bus_label (1-tabanlı) kullanırken aday listesi 0-tabanlı indeks gösterirse
    aynı düğüm iki ayrı numarayla görünür; bu eşleme onu engeller.
    """
    now = now or datetime.now()
    stamp = now.strftime("%d.%m.%Y %H:%M")

    n = int(diagnosis["n_nodes"])
    mask = diagnosis.get("sensor_mask", [])
    coverage = (sum(mask) / n) if mask else 1.0
    exp_acc, exp_key = _expected_accuracy(coverage)

    conf = float(diagnosis.get("confidence", 0.0))
    unc = float(diagnosis.get("uncertainty", 0.0))
    fault_type = diagnosis.get("fault_type_tr", "-")
    is_healthy = diagnosis.get("fault_type") == "healthy"

    if is_healthy:
        status = "ok"
    elif conf >= 0.60 and coverage >= 0.7:
        status = "crit"
    else:
        status = "warn"

    probs = diagnosis.get("node_probs", [])
    top = sorted(range(len(probs)), key=lambda i: -probs[i])[:3] if probs else []
    label = diagnosis.get("bus_label", str(diagnosis.get("fault_node", "-")))

    def nlabel(i: int) -> str:
        if node_labels and 0 <= i < len(node_labels):
            return str(node_labels[i])
        return str(i)

    subject = (f"[SENTINEL] {SEVERITY_TR[status]} · {grid_label} · "
               + (f"{fault_type} · düğüm {label}" if not is_healthy
                  else "arıza yok") + f" · {stamp}")

    # ---------------- düz metin ----------------
    lines = [
        "SENTINEL — ŞEBEKE DURUM RAPORU",
        "=" * 46,
        f"Şebeke      : {grid_label}",
        f"Zaman       : {stamp}",
        f"Talep eden  : {requested_by}",
        f"Genel durum : {SEVERITY_TR[status]}",
        "",
    ]
    if is_healthy:
        lines += ["Aktif arıza bulunmadı. Ölçümler normal aralıkta.", ""]
    else:
        lines += [
            "TEŞHİS",
            "-" * 46,
            f"Arıza türü      : {fault_type}",
            f"Kaynak düğüm    : {label}",
            f"Güven           : {_fmt_pct(conf)}",
            f"Belirsizlik (σ) : {unc:.3f}",
        ]
        if top:
            lines.append("En olası adaylar: " + ", ".join(
                f"düğüm {nlabel(i)} ({_fmt_pct(probs[i])})" for i in top))
        lines.append("")
    lines += [
        "ÖLÇÜM GÜVENİLİRLİĞİ",
        "-" * 46,
        f"Sensör kapsaması : {_fmt_pct(coverage)} ({int(sum(mask))}/{n} düğüm)",
        f"Beklenen isabet  : {_fmt_pct(exp_acc)} "
        f"(bu kapsama seviyesinde ölçülmüş değer)",
        "",
    ]
    if coverage < 0.7:
        lines += [
            "! UYARI: Sensör kapsaması düşük. Teşhis bölgeyi işaret eder,",
            "  tam düğüm garantisi vermez. Ölçüm noktalarını bitişik kümeler",
            "  hâlinde artırmak doğruluğu belirgin yükseltir.",
            "",
        ]
    lines += [
        "Bu rapor SENTINEL tarafından otomatik üretilmiştir.",
        "Teşhis kararı fizik-bilgili graf modeliyle üretilir; nihai müdahale",
        "kararı saha ekibinindir.",
    ]
    text = "\n".join(lines)

    # ---------------- HTML ----------------
    tone = {"ok": "#0a9e73", "warn": "#c98a12", "crit": "#e14a2b"}[status]
    esc = _html.escape
    rows = [
        ("Şebeke", esc(grid_label)),
        ("Zaman", esc(stamp)),
        ("Talep eden", esc(requested_by)),
    ]
    diag_rows = [] if is_healthy else [
        ("Arıza türü", f"<b>{esc(fault_type)}</b>"),
        ("Kaynak düğüm", f"<b>{esc(str(label))}</b>"),
        ("Güven", _fmt_pct(conf)),
        ("Belirsizlik (σ)", f"{unc:.3f}"),
    ]
    cand_html = ""
    if top and not is_healthy:
        items = "".join(
            f'<li style="margin:2px 0">Düğüm <b>{esc(nlabel(i))}</b> — '
            f'{_fmt_pct(probs[i])}</li>' for i in top)
        cand_html = (
            '<p style="margin:14px 0 4px;font-size:13px;color:#42597a">'
            'En olası adaylar</p>'
            f'<ol style="margin:0;padding-left:20px;font-size:14px">{items}</ol>')

    warn_html = ""
    if coverage < 0.7:
        warn_html = (
            '<div style="margin-top:16px;padding:12px 14px;border-radius:8px;'
            'background:#fdf6e3;border-left:3px solid #c98a12;font-size:13px;'
            'color:#6b5310">'
            '<b>Sensör kapsaması düşük.</b> Teşhis bölgeyi işaret eder, tam düğüm '
            'garantisi vermez. Ölçüm noktalarını bitişik kümeler hâlinde artırmak '
            'doğruluğu belirgin yükseltir.</div>')

    def table(pairs):
        return "".join(
            f'<tr><td style="padding:6px 12px 6px 0;color:#42597a;font-size:13px;'
            f'white-space:nowrap">{k}</td>'
            f'<td style="padding:6px 0;font-size:14px;color:#0d223c">{v}</td></tr>'
            for k, v in pairs)

    html_doc = f"""<!doctype html>
<html lang="tr"><head><meta charset="utf-8"></head>
<body style="margin:0;background:#f2f5f9;padding:24px;
 font-family:-apple-system,Segoe UI,Roboto,Helvetica,Arial,sans-serif">
<div style="max-width:600px;margin:0 auto;background:#fff;border-radius:12px;
 overflow:hidden;box-shadow:0 2px 12px rgba(20,40,70,.08)">
  <div style="background:#0d223c;padding:18px 24px">
    <div style="color:#7fe3c4;font-size:11px;letter-spacing:2px">SENTINEL</div>
    <div style="color:#fff;font-size:18px;font-weight:700;margin-top:2px">
      Şebeke Durum Raporu</div>
  </div>
  <div style="padding:8px 24px 0">
    <div style="display:inline-block;margin:16px 0 4px;padding:6px 14px;
     border-radius:99px;background:{tone}1a;color:{tone};font-weight:700;
     font-size:13px;letter-spacing:.5px">{SEVERITY_TR[status]}</div>
  </div>
  <div style="padding:8px 24px 4px">
    <table style="border-collapse:collapse;width:100%">{table(rows)}</table>
  </div>
  {'<div style="padding:4px 24px"><hr style="border:0;border-top:1px solid #e3e9f1;margin:12px 0"><table style="border-collapse:collapse;width:100%">' + table(diag_rows) + '</table>' + cand_html + '</div>' if diag_rows else '<div style="padding:4px 24px;font-size:14px;color:#0d223c">Aktif arıza bulunmadı. Ölçümler normal aralıkta.</div>'}
  <div style="padding:4px 24px 20px">
    <hr style="border:0;border-top:1px solid #e3e9f1;margin:12px 0">
    <p style="margin:0 0 8px;font-size:13px;color:#42597a">Ölçüm güvenilirliği</p>
    <table style="border-collapse:collapse;width:100%">{table([
      ("Sensör kapsaması", f"{_fmt_pct(coverage)} ({int(sum(mask))}/{n} düğüm)"),
      ("Beklenen isabet", f"{_fmt_pct(exp_acc)} <span style='color:#7089a6;font-size:12px'>(bu kapsamada ölçülmüş)</span>"),
    ])}</table>
    {warn_html}
  </div>
  <div style="padding:14px 24px;background:#f7f9fc;border-top:1px solid #e3e9f1;
   font-size:11.5px;color:#7089a6;line-height:1.6">
    Bu rapor SENTINEL tarafından otomatik üretilmiştir. Teşhis fizik-bilgili graf
    modeliyle hesaplanır; nihai müdahale kararı saha ekibinindir.
  </div>
</div></body></html>"""

    return StatusReport(
        subject=subject, text=text, html=html_doc, status=status,
        payload={"grid": grid_label, "timestamp": now.isoformat(timespec="seconds"),
                 "requested_by": requested_by, "status": status,
                 "fault_type": fault_type, "node": label, "confidence": conf,
                 "uncertainty": unc, "coverage": round(coverage, 3),
                 "expected_accuracy": round(exp_acc, 3),
                 "expected_accuracy_at": exp_key,
                 "top_candidates": [{"node": nlabel(i), "index": i,
                                     "p": round(float(probs[i]), 4)}
                                    for i in top]})
