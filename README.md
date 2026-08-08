# SENTINEL

**Sentetik Destekli, Fizik-Bilgili Şebeke Arıza Teşhis ve Konumlandırma Platformu**

FaultVerse (sentetik veri motoru) + TopoFault (graf tabanlı teşhis) entegrasyonu.
Staj projesi · 27 Temmuz – 4 Eylül 2026.

## Fikir

İki tamamlayıcı sistem tek bir **kapalı döngüde** birleşir:

- **FaultVerse (Modül A):** Nadir ve pahalı arıza verisini, fizik tabanlı
  simülasyon (pandapower) + koşullu VAE ile üretir; her üretimi **5 boyutlu
  kalite skoruyla** (istatistiksel, spektral, fiziksel, çeşitlilik, aşağı-akış)
  doğrular.
- **TopoFault (Modül B):** Şebekeyi graf olarak modeller; GRU + GATv2
  uzay-zamansal GNN, **Kirchhoff residüeli tabanlı fizik-bilgili kayıpla**
  arızanın kaynak düğümünü, türünü ve şiddetini bulur. MC-dropout ile
  belirsizlik verir.
- **Kapalı döngü:** TopoFault'un sınıf bazlı doğrulama F1'i, FaultVerse'in
  üretim kotasını belirler — zayıf tanınan sınıflara daha çok sentetik örnek
  üretilir (üret → doğrula → konumlandır → geri besle).

## Deney tasarımı

- Eğitim topolojisi: **IEEE 33-bus** · Görülmemiş (inductive) test: **CIGRE MV**
- Arıza sınıfları: sağlıklı, kısa devre, hat kopması, aşırı yük,
  **faz dengesizliği (nadir sınıf)**
- **Üç fazlı dengesiz simülasyon** (`runpp_3ph`): sınıflar vekil sinyallerle
  değil, gerçek simetrikli bileşen imzalarıyla ayrışır. Ölçüm kanalları:
  `|V1|, ∠V1, P, Q, V2/V1, V0/V1`. Arıza şiddeti **IEC 60909** tek-faz kısa
  devre akımıyla bara bazında ölçeklenir.

  | sınıf | V2/V1 | V0/V1 | \|V1\| |
  |---|---|---|---|
  | sağlıklı | %0,06 | %0,03 | 1,000 |
  | kısa devre (faz-toprak, yıldız) | %2,2 | **%6,2** | 0,947 |
  | hat kopması | — | — | **0,000** |
  | aşırı yük | %0,2 | %0,04 | **0,942** |
  | faz dengesizliği (delta) | **%3,2** | %0,03 | 0,961 |

  Faz dengesizliği delta bağlıdır (toprak yolu yok → V0 üretmez); faz-toprak
  kısa devresi yıldız bağlıdır (V0 üretir). Nadir sınıfın ayırt edilebilirliği
  bu gerçek fizik farkından gelir. Doğrulama: `python tests/test_3ph.py`
- Sensörler arıza elemanını görmez; model arızayı yalnızca yayılan etkisinden
  (gerilim çökmesi, akış değişimi) ve SNR-normalize Kirchhoff residüelinden bulur.
- **Kısmi gözlenebilirlik:** senaryo başına sensör kapsaması %30/%50/%70/%100
  seviyelerinden örneklenir (trafo merkezi daima ölçülü). Maskeli düğümün ölçümü
  sağlıklı ortalamayla doldurulur, maske ayrı girdi kanalıdır; Kirchhoff
  residüeli yalnızca tüm girdileri ölçülü düğümlerde hesaplanır (sızıntısız).
  Başarı, kapsama seviyesine göre katmanlı raporlanır (`fig_coverage.png`).
- Ablasyon merdiveni: baseline GNN → + uzay-zamansal → + fizik kaybı →
  + sentetik artırım. Ayrıca TSTR (yalnız gerçek / yalnız sentetik /
  gerçek+sentetik) ve %50-etiket deneyi.

### Hipotezler (rapor §4.2)

| # | Hipotez | Ölçüt |
|---|---------|-------|
| H1 | Sentetik artırım nadir sınıf F1'ini artırır | ≥ 5 puan |
| H2 | Fizik kaybı görülmemiş topolojide doğruluğu artırır | ≥ 4 puan |
| H3 | Sentetikle %50 daha az gerçek etiket yeter | eşdeğer F1 |
| H4 | Fizik tutarlılığı imkânsız tahminleri azaltır | ihlal oranında düşüş |

KPI: görülmemiş topolojide arıza yeri doğruluğu **≥ %80**.

## Çalıştırma

```bash
pip install -r requirements.txt
python tests/test_3ph.py                  # fizik doğrulamaları
python scripts/run_pipeline.py            # tam koşu
python scripts/run_pipeline.py --quick    # hızlı duman testi
python scripts/run_pipeline.py --reuse-data   # simülasyon önbelleğini kullan
```

Çıktılar `outputs/` altına yazılır: `report.json` (tüm metrikler + hipotez
kontrolleri), `faultverse_data_card.json` (veri kartı), `figures/*.png`,
`models/*.pt`. Demo paneli için: `python scripts/build_demo.py` →
`outputs/demo_panel.html`.

### MATLAB + LED ortak demosu

Python/TopoFault tek tahmin kaynağıdır. Aynı kör tahmin Raspberry Pi LED
maketine ve isteğe bağlı MATLAB topoloji görünümüne gönderilebilir. MATLAB
topolojileri Python şebekelerinden üretir; ayrı bir hard-coded graf kullanmaz.

```bash
python scripts/export_demo_topologies.py
python scripts/led_bridge.py --dry-run \
  --matlab-feed matlab/live_feed.jsonl --reset-matlab-feed
```

MATLAB tarafında:

```matlab
sentinel_led_demo('live_feed.jsonl', 'live')
```

Tahmin sırasında top-3 aday gösterilir; gerçek düğüm ayrı `reveal` olayıyla
sonradan açılır. Ayrıntılar için `matlab/README.md`.

## Paket yapısı

```
sentinel/
  sim/         pandapower şebekeleri, arıza senaryoları, Kirchhoff residüeli
  data/        veri sözleşmesi (rapor §5.3), graf veri seti, normalizasyon
  faultverse/  koşullu VAE, 5 boyutlu kalite skoru
  topofault/   uzay-zamansal GNN, fizik kaybı (PINN), eğitim, MC-dropout
  integrate/   A→B enjeksiyon hattı, kapalı döngü üretim kotası
  evalx/       metrikler, ablasyon/TSTR deneyleri, figürler
scripts/       run_pipeline.py (uçtan uca), build_demo.py (demo paneli),
               led_bridge.py (teşhis → Raspberry Pi LED köprüsü)
hardware/      LED sunucusu ve maket bağlantı şeması — bkz. hardware/README.md
matlab/        IEEE33/CIGRE ortak JSONL akışını gösteren MATLAB demo istemcisi
web/           React tanıtım sitesi (Vite + TS + Tailwind) — bkz. web/README.md
docs/          veri seti uygunluk matrisi
```

## Ekip

Ayşenisa Yaşar (ML/entegrasyon) · Beyza Sağ (veri tabanı) ·
Yunus Emre Yazıcıoğlu (frontend/görselleştirme) · Barış Taşkeser (LED demo)
