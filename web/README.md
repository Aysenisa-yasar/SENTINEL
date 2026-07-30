# SENTINEL Tanıtım Sitesi

Tek sayfalık, tamamen çalışır ürün sitesi — React + TypeScript + Vite + Tailwind CSS.

Koyu, profesyonel enerji-teknolojisi kontrol merkezi tasarım dili; IEEE 33-bus
yapısını izleyen interaktif topoloji haritası, canlı kontrol paneli, FaultVerse
sentetik veri üretim simülasyonu, TopoFault model akışı, sistem mimarisi,
deney panosu ve LED maketli fiziksel demo animasyonu içerir.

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
