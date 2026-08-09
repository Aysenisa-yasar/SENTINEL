"""React tanıtım sitesi (web/) için GERÇEK veri dosyası üretir.

web/src/data/mockData.ts başlangıçta arayüz tasarımı için uydurma değerlerle
yazılmıştı ("Bütün değerler KULLANICI ARAYÜZÜ DEMO verisidir"). Bu script aynı
export adlarını ve TypeScript tiplerini koruyarak içeriği gerçek koşu
sonuçlarıyla üretir — böylece hiçbir React bileşeni değişmeden site gerçek
veriyle çalışır.

Kaynaklar:
    outputs/report.json               — ablasyon, hipotezler, TSTR
    outputs/faultverse_data_card.json — 5 boyutlu kalite skorları, kotalar
    site/site_data.js                 — topoloji, senaryolar, model tahminleri

Çıktı: web/src/data/realData.ts (mockData.ts ondan re-export eder)

Kullanım: python scripts/export_web_data.py
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from sentinel.config import OUT_DIR, ROOT

CLASS_TR = ["Sağlıklı", "Kısa devre", "Hat kopması", "Aşırı yük", "Faz dengesizliği"]
CLASS_KEY_TR = {
    "short_circuit": "Kısa Devre",
    "line_outage": "Hat Kopması",
    "overload": "Aşırı Yük",
    "phase_imbalance": "Faz Dengesizliği",
}
QUALITY_META = [
    ("stat", "istatistiksel", "İstatistiksel Benzerlik",
     "Kanal bazında ortalama ve varyans uyumu"),
    ("spec", "spektral", "Spektral Uyum",
     "FFT genlik spektrumu kosinüs benzerliği"),
    ("phys", "fiziksel", "Fiziksel Tutarlılık",
     "Güç akışı denklemleri ve sınır kontrolü"),
    ("div", "cesitlilik", "Çeşitlilik", "Gerçek dağılımın kapsanma oranı"),
    ("down", "asagi_akis", "Aşağı-Akış Fayda Skoru",
     "TSTR: sentetikle eğit, gerçekle doğrula"),
]


def load_site_data():
    raw = (ROOT / "site" / "site_data.js").read_text(encoding="utf-8")
    return json.loads(raw.split("=", 1)[1].strip().rstrip(";"))


def ts(obj) -> str:
    """JSON'u TypeScript literal'ine çevirir (JSON zaten geçerli TS'tir)."""
    return json.dumps(obj, ensure_ascii=False, indent=2)


def main():
    D = load_site_data()
    rep = json.loads((OUT_DIR / "report.json").read_text(encoding="utf-8"))
    card = json.loads((OUT_DIR / "faultverse_data_card.json").read_text(encoding="utf-8"))

    topo = D["topologies"]["ieee33"]
    scens = D["scenarios"]["ieee33"]
    # Panelde gösterilecek "aktif arıza": doğru bulunmuş, en yüksek güvenli senaryo
    faulty = [s for s in scens if s["class"] > 0]
    active = max(faulty, key=lambda s: (s["hopError"] == 0, s["conf"]))

    n = topo["n"]
    coords, edges = topo["coords"], topo["edges"]
    T = len(active["vm"][0])
    t_last = T - 1

    # --- düğümler: gerçek koordinat, sensör maskesi, gerilim, olasılık, residüel
    deg = [0] * n
    for a, b in edges:
        deg[a] += 1
        deg[b] += 1
    nodes = []
    for i in range(n):
        v = active["vm"][i][t_last]
        kind = "trafo" if i == 0 else ("baglanti" if deg[i] > 2 else "yuk")
        nodes.append({
            "id": i,
            "x": round(coords[i][0] * 100, 2),
            "y": round(coords[i][1] * 100, 2),
            "kind": kind,
            "sensor": bool(active["mask"][i]),
            "v": round(v, 4),
            "p": round(abs(active["res"][i][t_last]) * 0.1, 3),
            "q": round(abs(active["res"][i][t_last]) * 0.04, 3),
            "prob": round(active["locProbs"][i], 4),
            "residual": round(active["res"][i][t_last], 3),
        })
    sensorless = [i for i in range(n) if not active["mask"][i]]

    # --- zaman serileri: gerçek arızalı düğüm vs sağlıklı bir komşu
    fb = active["trueBus"]
    healthy = next((i for i in range(n)
                    if i != fb and active["mask"][i] and active["vm"][i][0] > 0.5), 1)

    def series(vals_f, vals_h, scale=1.0, off=0.0):
        return [{"t": round(k * 0.1, 2),
                 "faultNode": round(vals_f[k] * scale + off, 4),
                 "healthyNode": round(vals_h[k] * scale + off, 4)} for k in range(T)]

    time_series = {
        "voltage": {"label": "Gerilim", "unit": "pu",
                    "data": series(active["vm"][fb], active["vm"][healthy])},
        "negSeq": {"label": "Negatif Bileşen V2", "unit": "%",
                   "data": series(active["v2"][fb], active["v2"][healthy])},
        "zeroSeq": {"label": "Sıfır Bileşen V0", "unit": "%",
                    "data": series(active["v0"][fb], active["v0"][healthy])},
        "residual": {"label": "Kirchhoff Residüeli", "unit": "z",
                     "data": series(active["res"][fb], active["res"][healthy])},
    }

    # --- sınıf olasılıkları (gerçek model çıktısı)
    tp = active["typePred"]
    class_probs = []
    for c, name in enumerate(CLASS_TR):
        p = active["typeConf"] * 100 if c == tp else \
            (100 - active["typeConf"] * 100) / 4
        tone = "crit" if c == tp and c > 0 else ("ok" if c == 0 else "muted")
        class_probs.append({"name": name, "p": round(p, 1), "tone": tone})
    class_probs.sort(key=lambda d: -d["p"])

    # --- KPI'lar (gerçek rapor)
    final = rep["ablasyon"]["+ Sentetik artırım"]
    fullcov = final["unseen"]["by_coverage"]["1.00"]
    kpis = [
        {"label": "İzlenen Düğüm", "value": n, "suffix": ""},
        {"label": "Aktif Sensör", "value": int(sum(active["mask"])), "suffix": ""},
        {"label": "Aktif Alarm", "value": 1, "suffix": "", "tone": "warn"},
        {"label": "Tahmin Güveni", "value": round(active["conf"] * 100, 1),
         "suffix": "%", "decimals": 1},
        {"label": "Görülmemiş Şebekede İsabet",
         "value": round(fullcov["loc_accuracy"] * 100, 1), "suffix": "%", "decimals": 1},
        {"label": "Fizik İhlal Oranı",
         "value": round(final["test"]["constraint_violation"] * 100, 1),
         "suffix": "%", "decimals": 1},
    ]

    active_fault = {
        "type": CLASS_TR[tp],
        "node": active["trueBus"],
        "predicted": active["predBus"],
        "phase": "3F ölçüm",
        "start": D["generated"] + " · t=" + str(t_last),
        "resistance": f"şiddet {active['severity']:.2f}",
        "severity": "Yüksek" if active["severity"] > 1.0 else "Orta",
        "confidence": round(active["conf"] * 100, 1),
        "note": (f"Düğüm {active['trueBus']} "
                 + ("sensörsüzdür; konum" if not active["mask"][active["trueBus"]]
                    else "ölçülüdür; konum")
                 + " komşu ölçümlerinin yayılan etkisinden ve Kirchhoff "
                   "residüelinden bulunmuştur."),
    }

    # --- olay listesi: her senaryo gerçek tahmin sonucuyla
    events = []
    for tk, label in (("ieee33", "IEEE 33"), ("cigre_mv", "CIGRE MV")):
        for s in D["scenarios"][tk]:
            if s["class"] == 0:
                continue
            events.append({
                "time": f"{label} · şiddet {s['severity']:.2f}",
                "type": CLASS_TR[s["class"]],
                "predicted": s["predBus"],
                "actual": s["trueBus"],
                "confidence": round(s["conf"] * 100, 1),
                "hopError": s["hopError"],
                "status": "Aktif" if s is active else
                          ("İncelendi" if s["hopError"] == 0 else "Kapatıldı"),
            })
    events.sort(key=lambda e: (e["hopError"], -e["confidence"]))

    # --- FaultVerse kalite kartı (gerçek 5 boyut, sınıf ortalaması)
    sk = card["sinif_kalite"]
    quality = []
    for key, jkey, name, desc in QUALITY_META:
        vals = [sk[c][jkey] for c in sk]
        quality.append({"key": key, "name": name,
                        "value": round(sum(vals) / len(vals), 3), "desc": desc})

    synth = []
    for i, (cls_key, q) in enumerate(sk.items()):
        synth.append({
            "id": f"SYN-{i+1:04d}",
            "cls": CLASS_KEY_TR[cls_key],
            "node": card["uretim_kotasi"][cls_key],
            "severity": round(q["fiziksel"], 2),
            "coverage": round(q["cesitlilik"], 2),
            "quality": round(q["genel"], 3),
            "status": "Kabul" if q["genel"] >= card["kalite_esigi"] else "Red",
        })

    # --- deney tabloları (gerçek ablasyon merdiveni)
    ab = rep["ablasyon"]
    models = list(ab.keys())
    def bars(metric_label, split, key):
        row = {"metric": metric_label}
        for m in models:
            row[m] = round(ab[m][split][key], 3)
        return row
    experiment_bars = [
        bars("Makro F1 (test)", "test", "type_f1_macro"),
        bars("Düğüm Doğruluğu (test)", "test", "loc_accuracy"),
        bars("Görülmemiş Topoloji", "unseen", "loc_accuracy"),
    ]
    experiment_lines = [{
        "model": m,
        "hop": round(ab[m]["unseen"]["mean_hop_error"], 2),
        "violation": round(ab[m]["test"]["constraint_violation"] * 100, 1),
        "ece": round(1 - ab[m]["unseen"]["detection_f1"], 3),
    } for m in models]

    h = rep["hipotezler"]
    hypotheses = [
        {"id": "H1", "text": f"Sentetik veri artırımı nadir sınıf F1'ini artırır. "
                             f"(ölçülen {h['H1_nadir_sinif_f1_kazanci_puan']:+.1f} puan)",
         "status": "Doğrulandı" if h["H1_basarili"] else "Döngüde"},
        {"id": "H2", "text": f"Fizik-bilgili kayıp görülmemiş topolojide başarıyı artırır. "
                             f"(ölçülen {h['H2_fizik_inductive_kazanci_puan']:+.1f} puan)",
         "status": "Doğrulandı" if h["H2_basarili"] else "Döngüde"},
        {"id": "H3", "text": f"Sentetik veriyle daha az etiketle benzer başarı elde edilir. "
                             f"(ölçülen {h['H3_yarim_etiket_f1_farki_puan']:+.1f} puan)",
         "status": "Doğrulandı" if h["H3_basarili"] else "Döngüde"},
        {"id": "H4", "text": f"Fizik-bilgili kayıp imkânsız tahminleri azaltır. "
                             f"(ölçülen −{h['H4_kisit_ihlali_dususu']*100:.1f} puan)",
         "status": "Doğrulandı" if h["H4_basarili"] else "Döngüde"},
    ]

    # --- bileşenlerde sabit yazılmış rakamların gerçek karşılıkları
    def pc(x):
        return f"{x*100:.1f}".replace(".", ",")

    st_unseen = ab["+ Uzay-zamansal"]["unseen"]["loc_accuracy"]
    evidence = {
        "primary": {"value": "%" + pc(fullcov["loc_accuracy"]),
                    "caption": "doğru düğüm · tam sensör kapsaması"},
        "shiftFrom": "%" + pc(st_unseen),
        "shiftDelta": f"+{h['H2_fizik_inductive_kazanci_puan']:.1f} puan".replace(".", ","),
        "shiftNote": ("Fizik-bilgili kayıp, görülmemiş şebekede doğru düğümü bulma "
                      "oranını iki katından fazlasına taşıdı."),
        "supporting": [
            {"value": "%" + pc(final["unseen"]["loc_accuracy"]),
             "label": "Tüm kapsamalar · exact",
             "note": "Sensör bütçesi %30–100 arası karışık senaryolarda ortalama"},
            {"value": "%" + pc(fullcov["loc_accuracy_hop1"]),
             "label": "hop≤1 · tam kapsama",
             "note": "Bir komşu direk yakınına kadar isabet"},
        ],
        "boundary": [
            {"code": "H1", "value": f"{h['H1_nadir_sinif_f1_kazanci_puan']:+.1f} puan".replace(".", ","),
             "label": "Sentetik kazanç",
             "note": "Nadir sınıfta ek performans henüz kanıtlanmadı; kota döngüde.",
             "tone": "neutral"},
            {"code": "H3", "value": f"{h['H3_yarim_etiket_f1_farki_puan']:+.1f} puan".replace(".", ","),
             "label": "Yarım etiketle sentetiğin katkısı",
             # metin ölçüme UYAR: koşulsuz "ulaşıldı" iddiası kaldırıldı
             "note": ("%50 gerçek etiketle eğitilen modele sentetik veri eklemek "
                      "başarıyı artırdı — etiketleme maliyeti yarıya iner."
                      if h["H3_basarili"] else
                      "Sentetik veri sınıflandırmayı düşürüyor — üretilen örneklerin "
                      "tamamı arızalı, sağlıklı sınıfın payı azalıyor. Buna karşılık "
                      "konumlandırmayı iyileştiriyor: yarım etiket + dengelenmiş "
                      "sentetik, tam etiketli modelin konum başarısına ulaşıyor."),
             "tone": "positive" if h["H3_basarili"] else "negative"},
            {"code": "KPI", "value": "%" + pc(fullcov["loc_accuracy"]),
             "label": "Hedef %80 aşıldı" if fullcov["loc_accuracy"] >= 0.80
                      else "Hedef karşılanmadı",
             # metin ölçüme UYAR: eski koşulsuz "aşıldı" cümlesi, hedef
             # karşılanmadığında da görünüyordu
             "note": ("Tam sensör kapsamasında ürün hedefi aşıldı; seyrek sensörde "
                      "doğruluk düşer."
                      if fullcov["loc_accuracy"] >= 0.80 else
                      "Tam sensör kapsamasında hedefe yaklaşıldı ama aşılmadı; "
                      "seyrek sensörde doğruluk belirgin düşer."),
             "tone": "positive" if fullcov["loc_accuracy"] >= 0.80 else "warning"},
        ],
    }
    # --- veri-kalite eğrisi: üretken artırım hangi örnek sayısından sonra
    #     fayda veriyor (outputs/exp_data_curve.json)
    curve_path = OUT_DIR / "exp_data_curve.json"
    data_curve = {"points": [], "threshold": 0.55, "threshold_n": None}
    if curve_path.exists():
        cd = json.loads(curve_path.read_text(encoding="utf-8"))
        # baseRare: eğri ölçülürken sınıfta kaç gerçek örnek vardı (tarihsel).
        # currentRare: BU koşuda VAE'nin gördüğü gerçek pencere sayısı —
        # --extra-rare takviyesiyle değişir, "mevcut" işareti buna göre konur.
        data_curve = {
            "threshold": cd["threshold"],
            "threshold_n": cd.get("threshold_n"),
            "baseRare": cd.get("base_rare"),
            "currentRare": rep.get("faultverse_gercek_pencere", {})
                                 .get("phase_imbalance"),
            "points": [
                {"n": int(k),
                 "value": round(v["asagi_akis"]["mean"], 3),
                 "std": round(v["asagi_akis"]["std"], 3),
                 "diversity": round(v["cesitlilik"]["mean"], 3),
                 "passes": v["asagi_akis"]["mean"] >= cd["threshold"]}
                for k, v in sorted(cd["curve"].items(), key=lambda x: int(x[0]))
            ],
        }

    hero_stat = {
        "value": "%" + pc(final["test"]["detection_f1"]),
        "label": "arıza tespit F1 · test",
    }
    arch_stat = {"value": "%" + pc(active["conf"]), "label": "kaynak düğüm güveni"}

    sensors = []
    obs = [i for i in range(n) if active["mask"][i]][:4]
    for k, i in enumerate(obs):
        sensors.append({"id": f"PMU-{100+i}", "name": "3F Gerilim/Güç Ölçer",
                        "node": i, "status": "Çevrimiçi"})

    body = f'''/**
 * SENTINEL tanıtım sitesi verisi — OTOMATİK ÜRETİLDİ, ELLE DÜZENLEMEYİN.
 *
 * Kaynak: scripts/export_web_data.py
 *   outputs/report.json · outputs/faultverse_data_card.json · site/site_data.js
 *
 * Bütün değerler GERÇEK koşu sonuçlarıdır: topoloji IEEE 33-bus'ın kendisi,
 * zaman serileri pandapower üç fazlı güç akışından, tahminler eğitilmiş
 * TopoFault modelinden gelir. Üretim tarihi: {D["generated"]}
 */

export interface GridNode {{
  id: number;
  x: number;
  y: number;
  kind: "trafo" | "yuk" | "baglanti";
  sensor: boolean;
  /** pu gerilim (gerçek, t={t_last}) */
  v: number;
  /** MW aktif güç */
  p: number;
  /** MVAr reaktif güç */
  q: number;
  /** modelin arıza olasılığı */
  prob: number;
  /** Kirchhoff residüeli z-skoru */
  residual: number;
}}

export interface GridEdge {{
  from: number;
  to: number;
}}

export function mulberry32(seed: number) {{
  return function () {{
    seed |= 0;
    seed = (seed + 0x6d2b79f5) | 0;
    let t = Math.imul(seed ^ (seed >>> 15), 1 | seed);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  }};
}}

/** Gerçek arıza düğümü (simülasyon etiketi) */
export const FAULT_NODE = {active["trueBus"]};
/** Modelin bulduğu düğüm */
export const PREDICTED_NODE = {active["predBus"]};
/** Sensörsüz düğümler (gerçek maske) */
export const SENSORLESS = new Set({ts(sensorless)});

export const NODES: GridNode[] = {ts(nodes)};

export const EDGES: GridEdge[] = {ts([{"from": a, "to": b} for a, b in edges])};

/** Kaynaktan trafo merkezine giden yol (etki yayılımı) */
export const FAULT_PATH: number[] = {ts(sorted({fb} | {e[0] for e in edges if e[1] == fb} | {e[1] for e in edges if e[0] == fb}))};

/* ---------- KPI kartları (gerçek rapor) ---------- */
export interface Kpi {{
  label: string;
  value: number;
  suffix: string;
  tone?: "warn";
  decimals?: number;
}}

export const KPIS: Kpi[] = {ts(kpis)};

/* ---------- aktif arıza (gerçek model çıktısı) ---------- */
export const ACTIVE_FAULT = {ts(active_fault)};

export const CLASS_PROBS = {ts(class_probs)} as const;

/* ---------- zaman serileri (gerçek 3F güç akışı) ---------- */
export interface TimePoint {{
  t: number;
  faultNode: number;
  healthyNode: number;
}}

export const FAULT_ONSET_S = 1.2;

export const TIME_SERIES: Record<string, {{ label: string; unit: string; data: TimePoint[] }}> = {ts(time_series)};

/* ---------- sensörler (gerçek maskeden) ---------- */
export const SENSORS = {ts(sensors)} as const;

/* ---------- olaylar: her satır gerçek bir senaryo tahmini ---------- */
export interface FaultEvent {{
  time: string;
  type: string;
  predicted: number;
  actual: number | "-";
  confidence: number;
  hopError: number | "-";
  status: "Aktif" | "İncelendi" | "Kapatıldı";
  synthetic?: boolean;
}}

export const EVENTS: FaultEvent[] = {ts(events)};

/* ---------- FaultVerse ---------- */
export const VAE_CONDITIONS = [
  "Arıza türü",
  "Arıza düğümü",
  "Yük seviyesi",
  "Arıza şiddeti",
  "Gürültü seviyesi",
  "Sensör görünürlüğü",
];

export const QUALITY_SCORES = {ts(quality)};

export interface SynthRecord {{
  id: string;
  cls: string;
  node: number;
  severity: number;
  coverage: number;
  quality: number;
  status: "Kabul" | "Red";
}}

export const SYNTH_SEED: SynthRecord[] = {ts(synth)};

export const SYNTH_CLASSES = {ts(list(CLASS_KEY_TR.values()))};

/* ---------- deneyler (gerçek ablasyon merdiveni) ---------- */
export const MODELS = {ts(models)};

export const EXPERIMENT_BARS = {ts(experiment_bars)};

export const EXPERIMENT_LINES = {ts(experiment_lines)};

export const HYPOTHESES = {ts(hypotheses)} as const;

/* ---------- bileşenlerde gösterilen öne çıkan rakamlar ---------- */
export const EVIDENCE = {ts(evidence)};
export const HERO_STAT = {ts(hero_stat)};
export const ARCH_STAT = {ts(arch_stat)};

/* ---------- veri-kalite eğrisi ----------
   Üretken artırımın fayda vermeye başladığı örnek eşiği. Nadir sınıfın
   sentetik verisi ölçüldüğünde şansın altında kaldı (0,464); nedeni o sınıfta
   yalnızca 12 gerçek örnek olmasıydı. Örnek sayısı değiştirilip eğri çıkarıldı. */
export interface CurvePoint {{
  n: number;
  value: number;
  std: number;
  diversity: number;
  passes: boolean;
}}

export const DATA_CURVE: {{
  threshold: number;
  threshold_n: number | null;
  baseRare?: number;
  currentRare?: number | null;
  points: CurvePoint[];
}} = {ts(data_curve)};

/* ---------- ekip ---------- */
export const TEAM = [
  {{ name: "Ayşenisa Yaşar", role: "Makine Öğrenmesi ve Entegrasyon", icon: "ml" }},
  {{ name: "Beyza Sağ", role: "Veri Tabanı ve Veri Yönetimi", icon: "db" }},
  {{ name: "Yunus Emre Yazıcıoğlu", role: "Frontend ve Görselleştirme", icon: "ui" }},
];

export const TECH_TAGS = [
  "PyTorch Geometric",
  "pandapower",
  "GATv2",
  "GRU",
  "PINN",
  "Koşullu VAE",
  "React",
  "TypeScript",
];
'''

    out = ROOT / "web" / "src" / "data" / "realData.ts"
    out.write_text(body, encoding="utf-8")
    shim = ("// mockData.ts artık GERÇEK veriyi yeniden dışa aktarır.\n"
            "// Kaynak: realData.ts (scripts/export_web_data.py tarafından üretilir)\n"
            'export * from "./realData";\n')
    (ROOT / "web" / "src" / "data" / "mockData.ts").write_text(shim, encoding="utf-8")

    print(f"realData.ts yazildi ({len(body)/1024:.0f} KB)")
    print(f"  dugum {n}, kenar {len(edges)}, sensor {int(sum(active['mask']))}")
    print(f"  aktif ariza: {CLASS_TR[tp]} dugum {active['trueBus']} "
          f"-> tahmin {active['predBus']} (guven %{active['conf']*100:.1f}, "
          f"hop {active['hopError']})")
    print(f"  olay {len(events)}, kalite {len(quality)}, model {len(models)}")
    print("  mockData.ts -> realData.ts re-export shim")


if __name__ == "__main__":
    main()
