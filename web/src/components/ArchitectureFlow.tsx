import { ACTIVE_FAULT } from "../data/mockData";
import { ChipIcon, GaugeIcon, GraphIcon, HexCubeIcon, LoopIcon, ShieldIcon, TargetIcon, WaveIcon } from "./icons";
import { Reveal, SectionHeader } from "./ui";

const STAGES = [
  { n: 1, title: "Şebeke Simülasyonu ve Sensör Verisi", desc: "Pandapower güç akışı, PMU/SCADA ölçümleri, sensör maskesi", Icon: WaveIcon },
  { n: 2, title: "FaultVerse Sentetik Veri Motoru", desc: "Koşullu VAE ile nadir arıza sınıflarından örnek üretimi", Icon: HexCubeIcon },
  { n: 3, title: "Kalite Kontrolü", desc: "5 boyutlu skor: istatistik, spektrum, fizik, çeşitlilik, fayda", Icon: ShieldIcon },
  { n: 4, title: "TopoFault Graf Sinir Ağı", desc: "GRU + GATv2 + fizik-bilgili kayıp ile eğitim", Icon: GraphIcon },
  { n: 5, title: "Arıza Teşhisi ve Konumlandırma", desc: "Tür, düğüm, şiddet ve MC-Dropout belirsizliği", Icon: TargetIcon },
  { n: 6, title: "Kapalı Döngü Geri Besleme", desc: "Sınıf bazlı F1 sonuçları üretim kotasını günceller", Icon: LoopIcon },
];

const LOOP = ["Üret", "Doğrula", "Eğit", "Konumlandır", "Hata Analizi", "Üretim Kotasını Güncelle", "Yeniden Üret"];

/** Sistem mimarisi: 6 aşama + kapalı döngü şeridi. */
export default function ArchitectureFlow() {
  return (
    <section id="mimari" className="relative py-24">
      <div className="mx-auto max-w-7xl px-5">
        <SectionHeader
          tag="05 / Sistem Mimarisi"
          title="Üretimden teşhise uzanan kapalı öğrenme döngüsü."
          desc="TopoFault sınıf bazlı doğrulama F1 sonuçlarını FaultVerse'e gönderir; F1 değeri düşük sınıflar için FaultVerse daha fazla örnek üretir. Sistem kendi zayıflığını kapatan bir döngüdür."
        />

        {/* aşama kartları */}
        <div className="grid gap-3.5 sm:grid-cols-2 lg:grid-cols-3">
          {STAGES.map((s, i) => (
            <Reveal key={s.n} delay={i * 70}>
              <div className="panel panel-hover group relative h-full overflow-hidden p-5">
                <div className="absolute right-3 top-3 font-['Manrope'] text-4xl font-extrabold text-primary/10 transition-colors group-hover:text-primary/20">
                  {String(s.n).padStart(2, "0")}
                </div>
                <div className="mb-3 inline-flex rounded-xl border border-primary/30 bg-primary/10 p-2.5">
                  <s.Icon className="h-5 w-5 text-primary" />
                </div>
                <h3 className="mb-1.5 font-['Manrope'] text-[15px] font-bold leading-snug">{s.title}</h3>
                <p className="text-[12.5px] leading-relaxed text-muted">{s.desc}</p>
                {/* mini veri süsü */}
                <MiniViz stage={s.n} />
              </div>
            </Reveal>
          ))}
        </div>

        {/* kapalı döngü */}
        <Reveal className="panel mt-6 overflow-hidden p-5">
          <div className="mb-4 flex items-center gap-2.5">
            <LoopIcon className="h-5 w-5 text-teal" />
            <span className="label-caps">Kapalı Döngü</span>
          </div>
          <div className="flex flex-wrap items-center gap-2">
            {LOOP.map((step, i) => (
              <div key={step} className="flex items-center gap-2">
                <span
                  className={`rounded-lg border px-3 py-2 text-[12px] font-medium ${
                    i === LOOP.length - 1
                      ? "border-teal/50 bg-teal/10 text-teal"
                      : "border-edge bg-bg2/60 text-ink"
                  }`}
                >
                  {step}
                </span>
                {i < LOOP.length - 1 && (
                  <svg width="16" height="10" viewBox="0 0 16 10" className="text-primary/60" aria-hidden>
                    <path d="M0 5h12M9 1l4 4-4 4" stroke="currentColor" strokeWidth="1.5" fill="none" />
                  </svg>
                )}
              </div>
            ))}
          </div>
          {/* dönüş oku */}
          <svg viewBox="0 0 800 34" className="mt-2 w-full text-teal/50" aria-hidden>
            <path d="M770 4 v14 a8 8 0 0 1 -8 8 H38 a8 8 0 0 1 -8 -8 V4" fill="none" stroke="currentColor" strokeWidth="1.4" strokeDasharray="6 5" className="fault-path" />
            <path d="M26 10 30 3 34 10" fill="none" stroke="currentColor" strokeWidth="1.4" />
          </svg>
          <p className="mt-1 text-center text-[11.5px] text-muted">
            Zayıf sınıfların F1 sonuçları üretim kotasına geri döner
          </p>
        </Reveal>
      </div>
    </section>
  );
}

/** Her aşama kartının altındaki küçük teknik süsleme. */
function MiniViz({ stage }: { stage: number }) {
  if (stage === 2 || stage === 6) {
    return (
      <div className="mt-3.5 flex items-end gap-1" aria-hidden>
        {[38, 62, 26, 78, 52, 88, 44].map((h, i) => (
          <span key={i} className="w-2 rounded-sm bg-primary/25" style={{ height: `${h * 0.34}px` }} />
        ))}
      </div>
    );
  }
  if (stage === 3) {
    return (
      <div className="mt-3.5 flex gap-1.5" aria-hidden>
        {["✓", "✓", "✓", "✓", "✕"].map((c, i) => (
          <span
            key={i}
            className={`flex h-5 w-5 items-center justify-center rounded border text-[10px] ${
              c === "✓" ? "border-ok/40 bg-ok/10 text-ok" : "border-crit/40 bg-crit/10 text-crit"
            }`}
          >
            {c}
          </span>
        ))}
      </div>
    );
  }
  if (stage === 5) {
    return (
      <div className="mt-3.5 flex items-center gap-2 text-[10.5px] text-muted" aria-hidden>
        <GaugeIcon className="h-4 w-4 text-warn" />
        Düğüm {ACTIVE_FAULT.predicted} · Güven{" "}
        {`%${ACTIVE_FAULT.confidence.toFixed(1).replace(".", ",")}`} · hop{" "}
        {ACTIVE_FAULT.predicted === ACTIVE_FAULT.node ? "0" : "1"}
      </div>
    );
  }
  if (stage === 4) {
    return (
      <div className="mt-3.5 flex items-center gap-1" aria-hidden>
        {[0, 1, 2].map((l) => (
          <span key={l} className="flex gap-1">
            {[0, 1, 2].map((i) => (
              <i key={i} className="node-pulse h-1.5 w-1.5 rounded-full bg-teal/60" style={{ animationDelay: `${l * 0.3 + i * 0.1}s` }} />
            ))}
            {l < 2 && <i className="mx-0.5 h-px w-3 self-center bg-primary/40" />}
          </span>
        ))}
      </div>
    );
  }
  return (
    <svg viewBox="0 0 120 20" className="mt-3.5 w-28 text-primary/40" aria-hidden>
      <path d="M0 12 Q10 4 20 11 T40 10 T60 13 T80 8 T100 11 T120 10" fill="none" stroke="currentColor" strokeWidth="1.4" />
    </svg>
  );
}
