# Gerçek Veri Seti Uygunluk Matrisi

SENTINEL'in "hiç gerçek veri görmedi" açığını kapatmak için taranan açık veri
setleri. Her aday kendi sayfasından doğrulandı (sütun adları, boyut, lisans);
erişilemeyen adaylar da kayıt amaçlı listelendi.

**Tarama tarihi:** 30 Temmuz 2026 · 28 aday · 5 kaynak ailesi

## Üç deney

| Kod | Deney | Gereken |
|---|---|---|
| **D1** | Simülasyonu gerçek yük profilleriyle sürmek | Zaman serisi yük/üretim; pandapower uyumu |
| **D2** | Çapraz TSTR: gerçek↔sim tür sınıflandırma transferi | V/I zaman serisi + arıza türü etiketi |
| **D3** | Simülatör kalibrasyonu | Arıza şiddeti/süresi/sıklığı istatistikleri |

Puanlama: **3** doğrudan uygun · **2** işe yarar, ön işleme ister · **1** sınırlı · **0** uygun değil.

## Özet matris

| Veri seti | Kaynak türü | Lisans | D1 | D2 | D3 |
|---|---|---|:--:|:--:|:--:|
| [FeederBW](https://zenodo.org/records/19550073) — 200 AG fideri, Netze BW | **gerçek DSO ölçümü** | CC BY 4.0 | **3** | 0 | 0 |
| [SimBench](https://simbench.de/en/download/datasets/) | temsili profil | ODbL | **3** | 0 | 0 |
| [PSML](https://zenodo.org/record/5130612) (TAMU) | gerçek yük + sim PMU | CC BY 4.0 | **3** | 1 | 0 |
| [EPİAŞ Şeffaflık](https://seffaflik.epias.com.tr/) — tüketim/üretim | **gerçek, Türkiye** | kurum koşulları | **3** | 0 | 0 |
| [Open Power System Data](https://data.open-power-system-data.org/time_series/) | gerçek, agregat | atıf zorunlu | 2 | 0 | 0 |
| [London SmartMeter](https://data.london.gov.uk/dataset/smartmeter-energy-use-data-in-london-households) | **gerçek hane ölçümü** | CC BY | 2 | 0 | 0 |
| [GESL](https://gesl.ornl.gov/) (ORNL/LLNL) | **gerçek PMU + PoW** | açık, kayıt | 0 | **2** | **2** |
| [LBNL µPMU Event Library](https://github.com/LBNL-ETA/pmu_event_library) | **gerçek 120 Hz fazör** | LBNL bildirimi | 1 | **2** | **2** |
| [ODCEAMPFMVR](https://ieee-dataport.org/documents/operational-data-set-cleaning-and-evaluation-ai-models-predicting-faults-medium-voltage) — Peru recloser | **gerçek OG işletme** | belirsiz | 2 | 1 | **2** |
| [EPİAŞ Kesinti Kayıtları](https://seffaflik.epias.com.tr/) | **gerçek, Türkiye** | kurum koşulları | 0 | 0 | **2** |
| [Kaggle "Electrical Fault Detection"](https://www.kaggle.com/datasets/esathyaprakash/electrical-fault-detection-and-classification) | ⚠ Simulink simülasyonu | CC0 | 0 | 2 | 0 |
| [Mendeley 110 kV](https://data.mendeley.com/datasets/3dvjgvv5bz/2) | ⚠ PowerFactory sim. | CC BY 4.0 | 0 | 2 | 1 |
| [VSB Power Line](https://www.kaggle.com/competitions/vsb-power-line-fault-detection) | **gerçek saha** (kısmi deşarj) | yarışma kuralları | 0 | 1 | 1 |
| [lucasalex13 500 kV](https://www.kaggle.com/datasets/lucasalex13/fault-in-electrical-power-systems) | ⚠ ATP simülasyonu | belirsiz | 0 | 1 | 1 |
| [CER İrlanda](https://www.ucd.ie/issda/data/commissionforenergyregulationcer/) | gerçek hane | başvuru + yeniden dağıtım yasak | 2 | 0 | 0 |
| [GEFCom2014](http://blog.drhongtao.com/2017/03/gefcom2014-load-forecasting-data.html) | gerçek, tek bölge | atıf | 1 | 0 | 0 |
| [TEİAŞ istatistikleri](https://www.teias.gov.tr/turkiye-elektrik-uretim-iletim-istatistikleri) | gerçek, yıllık agregat | kamu | 1 | 0 | 1 |

### Elenenler

| Veri seti | Neden |
|---|---|
| Power System Faults Dataset (Ziya) | Elektriksel imza yok; sayfası "synthetic records" diyor, konum lat/long |
| Electrical System Fault Diagnosis (Vyas) | Satırların %78-93'ü birebir tekrar, başlık bozuk, döner makine verisi |
| Electric Fault-Line Detection | Sayfa 404 — kaldırılmış |
| DOE/EPRI Disturbance Library | `pqmon.epri.com` erişilemiyor (site ölü) |
| Power distribution network fault data (IEEE DataPort) | Sayfa yer tutucu, dosya yüklenmemiş |

## En kritik bulgu

**Arıza konumu etiketli gerçek veri açık kaynakta yok.** Konum etiketi taşıyan
her aday (lucasalex13, Mendeley 110 kV) simülasyon çıktısı. Bu, TopoFault'un
*konumlandırma* kafasının gerçek veriyle test edilemeyeceği anlamına gelir —
raporda bu sınır açıkça yazılmalı, "gerçek veriyle doğrulandı" izlenimi
verilmemelidir.

İkinci uyarı: Kaggle'da "gerçek arıza verisi" diye anılan setlerin neredeyse
tamamı MATLAB/Simulink, ATP veya PowerFactory çıktısıdır. Bunları kullanmak
yanlış değil — ama **sim→real değil, sim→sim (çapraz simülatör) transferi**
ölçtüğünüzü söylemek zorundasınız.

## Önerilen üç adım

**1. D1 — FeederBW + EPİAŞ (en yüksek getiri/emek).** FeederBW gerçek DSO
ölçümüdür ve CC BY 4.0'dır: 200 fiderin 1 dakikalık profilleri IEEE 33-bus
yüklerine normalize edilerek `_base_profile()` yerine konur. EPİAŞ ise
"Türkiye şebekesinden gerçek yük profili kullandık" cümlesini savunulabilir
kılar. SimBench yedek/karşılaştırma olarak kalsın (temsili olduğu belirtilerek).

**2. D2 — GESL veya LBNL µPMU ile çapraz TSTR.** Gerçek arıza sinyali içeren
tek iki ciddi aday. LBNL küçük ama formatı (120 Hz V/I fazör penceresi) bizim
24 adımlık pencereye en yakın olanı; GESL daha büyük ama ücretsiz kayıt ve
etiket taksonomisi doğrulaması gerektiriyor. **Bu adım 3-faz yükseltmesinden
sonra yapılmalı** — şu anki dengeli modelde faz kanalları yok.

**3. D3 — ODCEAMPFMVR + EPİAŞ kesinti kayıtları.** Peru recloser seti gerçek
1.191 OG arıza olayı verir (tür dağılımı, akım büyüklükleri); EPİAŞ kesinti
kayıtları süre/sıklık dağılımını verir. İkisi birlikte senaryo üretecindeki
şiddet ve süre parametrelerini gerçek istatistiklere oturtur.

## Metodolojik notlar

- **Lisans:** SimBench ODbL'dir (share-alike) — türev veri yayımlarsanız aynı
  lisansla paylaşma yükümlülüğü doğar. VSB yarışma kurallarına bağlıdır,
  ürünleşmede risklidir. FeederBW, PSML ve Mendeley CC BY 4.0 ile en rahatı.
- **Ölçek uyumsuzluğu:** Gerçek arıza setleri 40 MHz–120 Hz aralığında örneklenir;
  SENTINEL 24 adımlık yarı-statik pencerede çalışır. Her D2 denemesi bir
  yeniden örnekleme/RMS'e indirme adımı gerektirir ve bu adım sonucu etkiler —
  ablasyonda ayrı satır olarak raporlanmalı.
- **Kapsam:** Bu tarama 5 kaynak ailesini kapsadı; bağımsız kapsam eleştirmeni
  oturum limiti nedeniyle tamamlanamadı, dolayısıyla liste tüketici değildir.
