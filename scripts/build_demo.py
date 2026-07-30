"""Demo paneli üretici: outputs/report.json + figürleri tek bir kendine yeterli
HTML dosyasında birleştirir (outputs/demo_panel.html). Rapor §11 demo akışının
yazılım tarafı; LED maketi Raspberry Pi entegrasyonu ayrı adımdır.
"""
import base64
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from sentinel.config import OUT_DIR

CLASS_TR = {"healthy": "Sağlıklı", "short_circuit": "Kısa devre",
            "line_outage": "Hat kopması", "overload": "Aşırı yük",
            "phase_imbalance": "Faz dengesizliği"}


def img64(path: Path) -> str:
    return base64.b64encode(path.read_bytes()).decode()


def badge(ok: bool) -> str:
    return ('<span class="badge ok">BAŞARILI</span>' if ok
            else '<span class="badge no">HEDEFE ULAŞMADI</span>')


def main():
    report = json.loads((OUT_DIR / "report.json").read_text(encoding="utf-8"))
    card = json.loads((OUT_DIR / "faultverse_data_card.json").read_text(encoding="utf-8"))
    figs = {p.stem: img64(p) for p in (OUT_DIR / "figures").glob("*.png")}
    h = report["hipotezler"]
    demo = report["demo"]

    abl_rows = ""
    for name, res in report["ablasyon"].items():
        t, u = res["test"], res["unseen"]
        abl_rows += (f"<tr><td>{name}</td><td>{t['type_f1_macro']:.3f}</td>"
                     f"<td>{t['loc_accuracy']:.3f}</td><td>{u['loc_accuracy']:.3f}</td>"
                     f"<td>{u['mean_hop_error']:.2f}</td>"
                     f"<td>{t['constraint_violation']:.3f}</td></tr>")

    tstr_rows = ""
    for name, res in report["tstr"].items():
        label = {"yalniz_gercek": "Yalnız gerçek", "yalniz_sentetik": "Yalnız sentetik",
                 "gercek_arti_sentetik": "Gerçek + sentetik"}.get(name, name)
        tstr_rows += (f"<tr><td>{label}</td><td>{res['type_f1_macro']:.3f}</td>"
                      f"<td>{res['loc_accuracy']:.3f}</td></tr>")

    qual_rows = ""
    for cls, q in report["faultverse_kalite"].items():
        qual_rows += (f"<tr><td>{CLASS_TR.get(cls, cls)}</td>"
                      f"<td>{q['istatistiksel']:.2f}</td><td>{q['spektral']:.2f}</td>"
                      f"<td>{q['fiziksel']:.2f}</td><td>{q['cesitlilik']:.2f}</td>"
                      f"<td>{q['asagi_akis']:.2f}</td><td><b>{q['genel']:.2f}</b></td></tr>")

    hyp_cards = f"""
    <div class="card">H1 · Nadir sınıf F1 kazancı<br><b>{h['H1_nadir_sinif_f1_kazanci_puan']:+.1f} puan</b> (hedef ≥ 5) {badge(h['H1_basarili'])}</div>
    <div class="card">H2 · Fizik kaybının inductive katkısı<br><b>{h['H2_fizik_inductive_kazanci_puan']:+.1f} puan</b> (hedef ≥ 4) {badge(h['H2_basarili'])}</div>
    <div class="card">KPI · Görülmemiş topoloji konum doğruluğu<br><b>%{100*h['KPI_gorulmemis_topoloji_dogruluk']:.1f}</b> (hedef ≥ %80) {badge(h['KPI_basarili'])}</div>
    <div class="card">H3 · %50 etiketle F1 farkı<br><b>{h['H3_yarim_etiket_f1_farki_puan']:+.1f} puan</b> {badge(h['H3_basarili'])}</div>
    <div class="card">H4 · Fizik kısıt ihlali düşüşü<br><b>{h['H4_kisit_ihlali_dususu']:+.3f}</b> {badge(h['H4_basarili'])}</div>
    """

    fig_html = "".join(
        f'<figure><img src="data:image/png;base64,{figs[k]}" alt="{k}"></figure>'
        for k in ["fig_ablation", "fig_per_class_f1", "fig_inductive",
                  "fig_coverage", "fig_quality", "fig_demo_network"] if k in figs)

    html = f"""<!doctype html><html lang="tr"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>SENTINEL — Canlı Demo Paneli</title>
<style>
:root{{--bg:#0a1524;--panel:#0f2540;--line:#1c3a5e;--ink:#eaf2fb;--ink2:#a8bdd6;
--brand:#2fe0a6;--fault:#ff6a47;--topo:#4da3ff}}
body{{margin:0;background:var(--bg);color:var(--ink);
font-family:Inter,system-ui,Segoe UI,Arial,sans-serif;line-height:1.55}}
.wrap{{max-width:1100px;margin:0 auto;padding:28px 20px}}
h1{{letter-spacing:-.02em}} h1 small{{color:var(--brand);font-size:14px;display:block}}
h2{{border-bottom:1px solid var(--line);padding-bottom:8px;margin-top:36px}}
.cards{{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:12px}}
.card{{background:var(--panel);border:1px solid var(--line);border-radius:12px;
padding:14px;font-size:14px;color:var(--ink2)}} .card b{{color:var(--ink);font-size:20px}}
.badge{{font-size:11px;padding:2px 8px;border-radius:99px;font-weight:700}}
.badge.ok{{background:#0a3d2c;color:var(--brand)}} .badge.no{{background:#3d150a;color:var(--fault)}}
table{{border-collapse:collapse;width:100%;font-size:14px;margin:10px 0}}
th,td{{border:1px solid var(--line);padding:7px 10px;text-align:left}}
th{{background:var(--panel);color:var(--ink2)}}
figure{{margin:14px 0;background:#fff;border-radius:10px;padding:8px}}
img{{max-width:100%;display:block;margin:0 auto}}
.demo{{background:var(--panel);border:1px solid var(--line);border-left:4px solid var(--fault);
border-radius:10px;padding:16px;margin:14px 0}}
</style></head><body><div class="wrap">
<h1>SENTINEL <small>Sentetik Destekli, Fizik-Bilgili Şebeke Arıza Teşhisi — Canlı Demo Paneli</small></h1>

<h2>Hipotezler ve KPI</h2>
<div class="cards">{hyp_cards}</div>

<h2>Canlı teşhis (görülmemiş topoloji: CIGRE MV)</h2>
<div class="demo">Model, eğitimde <b>hiç görmediği</b> şebekede arızayı
<b>düğüm {demo['tahmin_dugum']}</b> olarak işaretledi
(gerçek: düğüm {demo['gercek_dugum']}) — güven
<b>{demo['guven']:.2f} ± {demo['belirsizlik_std']:.2f}</b> (MC-dropout).</div>

<h2>Ablasyon merdiveni</h2>
<table><tr><th>Varyant</th><th>Tür F1 (makro)</th><th>Konum doğruluğu</th>
<th>Görülmemiş konum</th><th>Hop hatası</th><th>Kısıt ihlali</th></tr>{abl_rows}</table>

<h2>TSTR — sentetik verinin aşağı-akış sınavı</h2>
<table><tr><th>Eğitim verisi</th><th>Tür F1 (makro)</th><th>Konum doğruluğu</th></tr>{tstr_rows}</table>

<h2>FaultVerse 5 boyutlu kalite kartı (eşik: {card['kalite_esigi']})</h2>
<table><tr><th>Sınıf</th><th>İstatistiksel</th><th>Spektral</th><th>Fiziksel</th>
<th>Çeşitlilik</th><th>Aşağı-akış</th><th>Genel</th></tr>{qual_rows}</table>

<h2>Figürler</h2>{fig_html}

<p style="color:var(--ink2);font-size:12px">Sentetik veriler köken/kalite
kayıtlarıyla saklanır ve gerçek verinin tamamlayıcısı olarak etiketlenir
(rapor §12). Üretim: <code>python scripts/run_pipeline.py</code></p>
</div></body></html>"""
    out = OUT_DIR / "demo_panel.html"
    out.write_text(html, encoding="utf-8")
    print(f"Demo paneli yazıldı: {out}")


if __name__ == "__main__":
    main()
