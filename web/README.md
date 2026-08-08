# SENTINEL Tanıtım Sitesi

Tek sayfalık, tamamen çalışır premium ürün sitesi — React + TypeScript + Vite + Tailwind CSS.

Sinematik "Orbital Grid Command" enerji-teknolojisi tasarım dili; IEEE 33-bus
yapısını izleyen interaktif topoloji haritası, canlı kontrol paneli, FaultVerse
sentetik veri üretim simülasyonu, TopoFault model akışı, sistem mimarisi,
deney panosu ve gerçek TopoFault kaydını oynatan tarayıcı tabanlı topoloji
demosu içerir. Web demosu için MATLAB veya Raspberry Pi gerekmez.

> Arayüzdeki bütün metrikler **demo verisidir** (`src/data/mockData.ts`);
> gerçek deney sonuçları `outputs/report.json` içinde üretilir.

## Çalıştırma

```bash
npm install
npm run dev
```

Tarayıcıda `http://localhost:5173` adresini açın.

Üretim derlemesi için:

```bash
npm run build
npm run preview
```

## Yapı

```
web/
├── index.html
├── package.json / vite.config.ts / tailwind.config.js
└── src/
    ├── main.tsx / App.tsx / index.css
    ├── hooks.ts              # useReveal (kaydırma animasyonu), useCountUp
    ├── data/mockData.ts      # tüm örnek veriler (IEEE 33-bus topolojisi dahil)
    └── components/
        ├── Navbar / HeroGrid / Footer
        ├── LiveDashboard / GridTopology / FaultDetails / TimeSeriesChart
        ├── FaultVerseSection / TopoFaultSection / ArchitectureFlow
        ├── ExperimentResults / PhysicalDemo / TeamSection
        └── icons.tsx / ui.tsx  # özgün SVG ikonlar, ortak arayüz parçaları
```

## Gerçek topoloji demosu

`public/demo/topologies.json`, Python tarafındaki pandapower ağlarından üretilen
ortak topoloji kataloğudur. `public/demo/live_feed.jsonl` ise TopoFault'ın
`scan → prediction → wait → reveal` olay kaydını taşır. Tarayıcı gerçek düğümü
tahmin aşamasında gizler, yalnız `reveal` olayında gösterir.

## Görsel sistem

- `public/images/sentinel-hero-cinematic-v2.png`: tam ekran hero arka planı.
- `public/images/sentinel-grid-atmosphere-v2.png`: demo ve mimari bölümlerinin atmosferik arka planı.
- Renk sistemi obsidyen, gece mavisi, elektrik cyan ve mint üzerine kuruludur;
  amber/kırmızı yalnız arıza ve uyarı bağlamında kullanılır.
- Görseller metinsiz ve filigransız üretilmiştir; okunabilirlik için koyu gradient
  perdeler ve azaltılmış hareket desteği uygulanır.
