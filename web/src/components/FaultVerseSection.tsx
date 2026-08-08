import { useCallback, useRef, useState } from "react";
import {
  QUALITY_SCORES,
  SYNTH_CLASSES,
  SYNTH_SEED,
  SynthRecord,
  VAE_CONDITIONS,
  mulberry32,
} from "../data/mockData";
import { HexCubeIcon } from "./icons";
import { DemoBadge, ProgressBar, Reveal, SectionHeader, StatusDot } from "./ui";

const FLOW = [
  "Pandapower Simülasyonu",
  "Koşullar",
  "Conditional VAE",
  "Sentetik Arıza Örneği",
  "Kalite Kontrolü",
  "TopoFault Eğitim Seti",
];

/** FaultVerse: veri akışı + kalite kartları + çalışan "Sentetik Veri Üret" butonu. */
export default function FaultVerseSection() {
  const [records, setRecords] = useState<SynthRecord[]>(SYNTH_SEED);
  const [quality, setQuality] = useState(QUALITY_SCORES);
  const [generating, setGenerating] = useState(false);
  const [activeStage, setActiveStage] = useState(-1);
  const counter = useRef(413);
  const rng = useRef(mulberry32(99));

  const generate = useCallback(() => {
    if (generating) return;
    setGenerating(true);
    // akış animasyonu: aşamalar sırayla yanar
    FLOW.forEach((_, i) => setTimeout(() => setActiveStage(i), i * 230));
    setTimeout(() => {
      const r = rng.current;
      const q = Number((0.62 + r() * 0.3).toFixed(2));
      const rec: SynthRecord = {
        id: `SYN-${String(counter.current++).padStart(4, "0")}`,
        cls: SYNTH_CLASSES[Math.floor(r() * SYNTH_CLASSES.length)],
        node: 2 + Math.floor(r() * 31),
        severity: Number((0.5 + r() * 2).toFixed(2)),
        coverage: [0.3, 0.5, 0.7, 1.0][Math.floor(r() * 4)],
        quality: q,
        status: q >= 0.55 ? "Kabul" : "Red",
      };
      setRecords((rs) => [rec, ...rs].slice(0, 6));
      setQuality((qs) =>
        qs.map((s) => ({
          ...s,
          value: Number(Math.min(0.98, Math.max(0.6, s.value + (r() - 0.5) * 0.05)).toFixed(2)),
        })),
      );
      setActiveStage(-1);
      setGenerating(false);
    }, FLOW.length * 230 + 500);
  }, [generating]);

  return (
    <section id="platform" className="relative py-24">
      <div className="mx-auto max-w-7xl px-5">
        <SectionHeader
          tag="03 / FaultVerse · Üret"
          title="Nadir arızalar için kontrollü bir sentetik evren."
          desc="FaultVerse, fizik tabanlı şebeke simülasyonlarından öğrendiği dağılımı koşullu VAE ile genişletir. Modelin zayıf tanıdığı arıza sınıflarından daha fazla örnek üretir. Aşağıdaki kalite skorları ve üretim kayıtları demo verisidir."
        />

        {/* veri akışı */}
        <Reveal className="panel relative overflow-hidden p-6">
          <div className="mb-6 flex items-center justify-between">
            <div className="flex items-center gap-2.5">
              <HexCubeIcon className="h-5 w-5 text-primary" />
              <span className="label-caps">Üretim Hattı</span>
            </div>
            <button onClick={generate} disabled={generating} className="btn-primary disabled:opacity-50">
              {generating ? (
                <>
                  <span className="h-3.5 w-3.5 animate-spin rounded-full border-2 border-sky border-t-transparent" />
                  Üretiliyor…
                </>
              ) : (
                "Sentetik Veri Üret"
              )}
            </button>
          </div>

          <div className="flex flex-wrap items-stretch gap-2">
            {FLOW.map((f, i) => (
              <div key={f} className="flex items-center gap-2">
                <div
                  className={`relative overflow-hidden rounded-xl border px-3.5 py-3 text-center text-[12px] font-medium transition-all duration-300 ${
                    activeStage === i
                      ? "border-teal bg-teal/15 text-teal shadow-glow"
                      : activeStage > i
                        ? "border-primary/50 bg-primary/10 text-sky"
                        : "border-edge bg-bg2/60 text-muted"
                  }`}
                >
                  {activeStage === i && (
                    <span className="scan-sweep absolute inset-y-0 left-0 w-1/3 bg-gradient-to-r from-transparent via-teal/20 to-transparent" />
                  )}
                  {f}
                </div>
                {i < FLOW.length - 1 && (
                  <svg width="18" height="10" viewBox="0 0 18 10" className="shrink-0 text-primary/60" aria-hidden>
                    <path d="M0 5h14M11 1l4 4-4 4" stroke="currentColor" strokeWidth="1.5" fill="none" />
                  </svg>
                )}
              </div>
            ))}
          </div>

          {/* koşullar */}
          <div className="mt-5 flex flex-wrap items-center gap-2">
            <span className="text-[11.5px] font-semibold text-muted">Koşullar:</span>
            {VAE_CONDITIONS.map((c) => (
              <span key={c} className="chip !text-[11px]">{c}</span>
            ))}
          </div>
        </Reveal>

        {/* kalite kartları */}
        <div className="mt-5 grid gap-3 sm:grid-cols-2 lg:grid-cols-5">
          {quality.map((q, i) => (
            <Reveal key={q.key} delay={i * 70}>
              <div className="panel panel-hover h-full p-4">
                <div className="text-[11px] font-bold uppercase tracking-wider text-muted">
                  {i + 1}. {q.name}
                </div>
                <div className="my-2.5 font-['Manrope'] text-2xl font-bold text-teal">
                  {q.value.toLocaleString("tr-TR", { minimumFractionDigits: 2 })}
                </div>
                <ProgressBar value={q.value * 100} tone={q.value >= 0.8 ? "ok" : "primary"} />
                <p className="mt-2.5 text-[11px] leading-relaxed text-muted">{q.desc}</p>
              </div>
            </Reveal>
          ))}
        </div>

        {/* üretim tablosu */}
        <Reveal className="panel mt-5 overflow-hidden">
          <div className="flex items-center justify-between border-b border-edge px-4 py-3">
            <span className="label-caps">Son Üretimler</span>
            <DemoBadge />
          </div>
          <div className="overflow-x-auto">
            <table className="w-full min-w-[640px] text-left text-[12.5px]">
              <thead>
                <tr className="border-b border-edge text-[11px] uppercase tracking-wider text-muted">
                  <th className="px-4 py-2.5 font-semibold">Kimlik</th>
                  <th className="px-4 py-2.5 font-semibold">Sınıf</th>
                  <th className="px-4 py-2.5 font-semibold">Hedef Düğüm</th>
                  <th className="px-4 py-2.5 font-semibold">Şiddet</th>
                  <th className="px-4 py-2.5 font-semibold">Sensör Kapsaması</th>
                  <th className="px-4 py-2.5 font-semibold">Kalite</th>
                  <th className="px-4 py-2.5 font-semibold">Durum</th>
                </tr>
              </thead>
              <tbody>
                {records.map((r) => (
                  <tr key={r.id} className="border-b border-edge/40 transition-colors last:border-0 hover:bg-primary/5">
                    <td className="px-4 py-2.5 font-mono text-[12px] text-sky">{r.id}</td>
                    <td className="px-4 py-2.5">{r.cls}</td>
                    <td className="px-4 py-2.5">{r.node}</td>
                    <td className="px-4 py-2.5">{r.severity.toLocaleString("tr-TR")}</td>
                    <td className="px-4 py-2.5">%{Math.round(r.coverage * 100)}</td>
                    <td className={`px-4 py-2.5 font-semibold ${r.quality >= 0.55 ? "text-teal" : "text-crit"}`}>
                      {r.quality.toLocaleString("tr-TR", { minimumFractionDigits: 2 })}
                    </td>
                    <td className="px-4 py-2.5">
                      <span className="inline-flex items-center gap-1.5">
                        <StatusDot status={r.status} />
                        <span className={r.status === "Kabul" ? "text-ok" : "text-crit"}>{r.status}</span>
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Reveal>
      </div>
    </section>
  );
}
