import { useCallback, useEffect, useRef, useState } from "react";
import { EDGES, FAULT_NODE, NODES } from "../data/mockData";
import { Reveal, SectionHeader } from "./ui";

type Phase = "idle" | "scan" | "analyze" | "result";

const STEPS = [
  "Kullanıcı arıza senaryosu seçer.",
  "Pandapower ölçüm verisi oluşturur.",
  "TopoFault arıza düğümünü tahmin eder.",
  "Tahmin web panelinde gösterilir.",
  "Raspberry Pi ilgili düğüm LED'ini yakar.",
];

/** Fiziksel demo: laptop + LED'li şebeke maketi + Raspberry Pi illüstrasyonu. */
export default function PhysicalDemo() {
  const [phase, setPhase] = useState<Phase>("idle");
  const [scanIdx, setScanIdx] = useState(-1);
  const timers = useRef<number[]>([]);

  const clearTimers = () => {
    timers.current.forEach((t) => window.clearTimeout(t));
    timers.current = [];
  };
  useEffect(() => clearTimers, []);

  const start = useCallback(() => {
    if (phase === "scan" || phase === "analyze") return;
    clearTimers();
    setPhase("scan");
    setScanIdx(-1);
    // düğümler sırayla mavi yanıp söner
    NODES.forEach((_, i) => {
      timers.current.push(window.setTimeout(() => setScanIdx(i), i * 70));
    });
    const scanMs = NODES.length * 70 + 250;
    timers.current.push(
      window.setTimeout(() => {
        setPhase("analyze");
        setScanIdx(-1);
      }, scanMs),
    );
    timers.current.push(window.setTimeout(() => setPhase("result"), scanMs + 1600));
  }, [phase]);

  const reset = useCallback(() => {
    clearTimers();
    setPhase("idle");
    setScanIdx(-1);
  }, []);

  return (
    <section id="demo" className="relative py-24">
      <div className="bg-gridlines pointer-events-none absolute inset-0" aria-hidden />
      <div className="relative mx-auto max-w-7xl px-5">
        <SectionHeader
          tag="Fiziksel Demo"
          title="Panelden makete: tahmin LED'de yanar"
          desc="SENTINEL yalnızca ekranda kalmaz; tahmin edilen arıza düğümü, Raspberry Pi kontrolündeki LED'li şebeke maketinde fiziksel olarak işaretlenir."
        />

        <div className="grid items-start gap-5 lg:grid-cols-[1fr_340px]">
          {/* laboratuvar sahnesi */}
          <Reveal>
            <div className="panel relative overflow-hidden p-6">
              <div className="grid gap-6 md:grid-cols-[1fr_1.15fr]">
                {/* laptop */}
                <div className="relative" style={{ perspective: "900px" }}>
                  <div
                    className="rounded-t-xl border border-edge bg-bg2 p-2 shadow-card"
                    style={{ transform: "rotateX(4deg)" }}
                  >
                    <div className="rounded-lg bg-bg p-3">
                      <div className="mb-2 flex items-center justify-between">
                        <span className="font-['Manrope'] text-[10px] font-bold tracking-[0.28em] text-sky">SENTINEL</span>
                        {/* kırmızı/turuncu yalnız arıza bağlamında: pencere noktaları nötr */}
                        <span className="flex gap-1">
                          <i className="h-1.5 w-1.5 rounded-full bg-muted/40" />
                          <i className="h-1.5 w-1.5 rounded-full bg-sky/40" />
                          <i className="h-1.5 w-1.5 rounded-full bg-primary/40" />
                        </span>
                      </div>
                      {/* mini panel */}
                      <div className="grid grid-cols-3 gap-1.5">
                        {["Güven", "Düğüm", "Süre"].map((k, i) => (
                          <div key={k} className="rounded-md border border-edge bg-bg2/80 p-1.5">
                            <div className="text-[7.5px] uppercase tracking-wider text-muted">{k}</div>
                            <div className={`text-[11px] font-bold ${phase === "result" ? "text-teal" : "text-muted"}`}>
                              {phase === "result" ? ["%92,7", "14", "1,42 sn"][i] : "—"}
                            </div>
                          </div>
                        ))}
                      </div>
                      <div className="relative mt-1.5 h-16 overflow-hidden rounded-md border border-edge bg-bg2/60">
                        <MiniWave active={phase !== "idle"} />
                        {phase === "analyze" && (
                          <span className="scan-sweep absolute inset-y-0 left-0 w-1/3 bg-gradient-to-r from-transparent via-primary/25 to-transparent" />
                        )}
                      </div>
                      <div className="mt-1.5 text-center text-[8.5px] text-muted">
                        {phase === "idle" && "Senaryo bekleniyor"}
                        {phase === "scan" && "Ölçüm verisi toplanıyor…"}
                        {phase === "analyze" && "TopoFault çıkarımı çalışıyor…"}
                        {phase === "result" && "Arıza konumlandırıldı: Düğüm 14"}
                      </div>
                    </div>
                  </div>
                  <div className="mx-auto h-2.5 w-[92%] rounded-b-xl border border-t-0 border-edge bg-bg2/90" />
                  <div className="mx-auto h-1 w-1/3 rounded-b-md bg-bg2/60" />

                  {/* raspberry pi */}
                  <div className="mt-5 flex items-center gap-3">
                    <div className="rounded-lg border border-ok/30 bg-[#0a2418] p-2.5 shadow-card">
                      <div className="mb-1 flex items-center gap-1.5">
                        <i className={`h-1.5 w-1.5 rounded-full ${phase === "idle" ? "bg-muted" : "bg-ok led-blink"}`} />
                        <span className="text-[8px] font-bold uppercase tracking-wider text-ok/80">Raspberry Pi</span>
                      </div>
                      <div className="grid grid-cols-10 gap-0.5">
                        {Array.from({ length: 20 }, (_, i) => (
                          <i key={i} className="h-1 w-1 rounded-[1px] bg-[#c9a227]/70" />
                        ))}
                      </div>
                    </div>
                    {/* bağlantı kablosu */}
                    <svg viewBox="0 0 90 24" className="h-6 w-24 text-primary/50" aria-hidden>
                      <path d="M2 12 C 30 2, 60 22, 88 12" fill="none" stroke="currentColor" strokeWidth="1.6" strokeDasharray="4 4" className={phase !== "idle" ? "fault-path" : ""} />
                    </svg>
                    <span className="text-[10px] text-muted">GPIO → LED maketi</span>
                  </div>
                </div>

                {/* LED maket */}
                <div className="rounded-xl border border-edge bg-[#03080e] p-3 shadow-card">
                  <div className="mb-1.5 flex items-center justify-between px-1">
                    <span className="text-[9.5px] font-bold uppercase tracking-[0.2em] text-muted">Şebeke Maketi</span>
                    <span className="text-[9.5px] text-muted">IEEE 33-bus · LED</span>
                  </div>
                  <svg viewBox="0 0 940 620" className="w-full" role="img" aria-label="LED'li şebeke maketi">
                    {EDGES.map((e) => {
                      const a = NODES.find((n) => n.id === e.from)!;
                      const b = NODES.find((n) => n.id === e.to)!;
                      return <line key={`${e.from}-${e.to}`} x1={a.x} y1={a.y} x2={b.x} y2={b.y} stroke="rgba(131,230,255,0.16)" strokeWidth="2" />;
                    })}
                    {NODES.map((n, i) => {
                      const isFault = n.id === FAULT_NODE;
                      const scanned = phase === "scan" && i <= scanIdx;
                      const lit = phase === "result" ? (isFault ? "crit" : "blue") : scanned ? "blue" : "off";
                      return (
                        <g key={n.id}>
                          {lit === "crit" && (
                            <circle cx={n.x} cy={n.y} r="16" fill="rgba(255,78,61,0.18)" className="led-alarm" />
                          )}
                          <circle
                            cx={n.x}
                            cy={n.y}
                            r={isFault ? 8 : 6}
                            fill={lit === "crit" ? "#FF4E3D" : lit === "blue" ? "#20C8F6" : "rgba(32,200,246,0.12)"}
                            className={
                              lit === "crit" ? "led-alarm" : phase === "scan" && i === scanIdx ? "led-blink" : ""
                            }
                            style={lit === "blue" ? { filter: "drop-shadow(0 0 4px rgba(32,200,246,0.8))" } : undefined}
                          />
                          {/* direk ayağı */}
                          <line x1={n.x} y1={n.y + 7} x2={n.x} y2={n.y + 13} stroke="rgba(127,155,171,0.4)" strokeWidth="1.4" />
                        </g>
                      );
                    })}
                  </svg>
                </div>
              </div>

              {/* sonuç kartı */}
              {phase === "result" && (
                <div className="absolute bottom-5 left-1/2 w-[min(420px,88%)] -translate-x-1/2 rounded-xl border border-crit/40 bg-bg2/95 p-4 shadow-card backdrop-blur-md">
                  <div className="mb-1 flex items-center justify-between">
                    <span className="label-caps !text-crit">Tahmin Sonucu</span>
                    <button onClick={reset} className="text-xs text-muted hover:text-ink">Sıfırla ✕</button>
                  </div>
                  <p className="text-[13px] leading-relaxed">
                    <span className="font-bold text-crit">Düğüm 14</span> · Faz-Toprak Kısa Devresi ·
                    Güven <span className="font-semibold text-teal">%92,7</span> — LED maketinde ilgili düğüm{" "}
                    <span className="text-crit">kırmızı</span> yanıyor.
                  </p>
                </div>
              )}
            </div>
          </Reveal>

          {/* adımlar + buton */}
          <Reveal delay={140}>
            <div className="panel p-5">
              <div className="label-caps mb-4">Demo Akışı</div>
              <ol className="space-y-3">
                {STEPS.map((s, i) => {
                  const active =
                    (phase === "scan" && i <= 1) ||
                    (phase === "analyze" && i === 2) ||
                    (phase === "result" && i >= 3);
                  return (
                    <li key={s} className="flex items-start gap-3">
                      <span
                        className={`mt-0.5 flex h-6 w-6 shrink-0 items-center justify-center rounded-full border text-[11px] font-bold transition-all duration-300 ${
                          active ? "border-teal bg-teal/15 text-teal shadow-glow" : "border-edge bg-bg2/60 text-muted"
                        }`}
                      >
                        {i + 1}
                      </span>
                      <span className={`text-[13px] leading-relaxed ${active ? "text-ink" : "text-muted"}`}>{s}</span>
                    </li>
                  );
                })}
              </ol>
              <button
                onClick={phase === "result" ? reset : start}
                disabled={phase === "scan" || phase === "analyze"}
                className="btn-primary mt-6 w-full disabled:opacity-50"
              >
                {phase === "idle" && "Demoyu Başlat"}
                {phase === "scan" && "Şebeke taranıyor…"}
                {phase === "analyze" && "Analiz ediliyor…"}
                {phase === "result" && "Demoyu Sıfırla"}
              </button>
            </div>
          </Reveal>
        </div>
      </div>
    </section>
  );
}

function MiniWave({ active }: { active: boolean }) {
  return (
    <svg viewBox="0 0 200 60" className="h-full w-full" preserveAspectRatio="none" aria-hidden>
      <path
        d="M0 30 Q10 20 20 30 T40 30 T60 30 T80 30 L96 30 L100 8 L104 48 L108 30 T128 30 T148 30 T168 30 T188 30 L200 30"
        fill="none"
        stroke={active ? "#FF8A32" : "rgba(32,200,246,0.4)"}
        strokeWidth="1.6"
      />
      <line x1="100" y1="4" x2="100" y2="56" stroke="#FF4E3D" strokeWidth="1" strokeDasharray="3 3" opacity={active ? 0.9 : 0.2} />
    </svg>
  );
}
