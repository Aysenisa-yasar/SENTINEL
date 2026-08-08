import { useMemo, useState } from "react";
import { ACTIVE_FAULT, EDGES, NODES, mulberry32 } from "../data/mockData";
import { DemoBadge, Reveal } from "./ui";

const HERO_FAULT_NODE = 22;
const HERO_FAULT_PATH = [1, 2, 19, 20, 21, 22];

/** SENTINEL'in sinematik açılış sahnesi ve dijital ikiz komuta konsolu. */
export default function HeroGrid() {
  const [hover, setHover] = useState<number | null>(null);
  const nodeMap = useMemo(() => new Map(NODES.map((node) => [node.id, node])), []);
  const hovered = hover ? nodeMap.get(hover) : null;

  const particles = useMemo(() => {
    const random = mulberry32(5);
    return Array.from({ length: 14 }, (_, index) => ({
      x: random() * 100,
      y: random() * 100,
      size: 1 + random() * 2.4,
      delay: random() * 7,
      key: index,
    }));
  }, []);

  const pathD = useMemo(() => {
    const points = HERO_FAULT_PATH.map((id) => nodeMap.get(id)!);
    return points.map((point, index) => `${index === 0 ? "M" : "L"}${point.x},${point.y}`).join(" ");
  }, [nodeMap]);

  return (
    <section id="genel-bakis" className="hero-scene relative isolate min-h-[100svh] overflow-hidden">
      <img
        src="/images/sentinel-hero-cinematic-v2.png"
        alt=""
        aria-hidden
        className="hero-media absolute inset-0 h-full w-full object-cover"
      />
      <div className="hero-veil pointer-events-none absolute inset-0" aria-hidden />
      <div className="hero-aurora hero-aurora-a pointer-events-none absolute" aria-hidden />
      <div className="hero-aurora hero-aurora-b pointer-events-none absolute" aria-hidden />
      <div className="bg-gridlines pointer-events-none absolute inset-0 opacity-55" aria-hidden />

      <div className="pointer-events-none absolute inset-0" aria-hidden>
        {particles.map((particle) => (
          <span
            key={particle.key}
            className="particle absolute rounded-full bg-primary/60"
            style={{
              left: `${particle.x}%`,
              top: `${particle.y}%`,
              width: particle.size,
              height: particle.size,
              animationDelay: `${particle.delay}s`,
            }}
          />
        ))}
      </div>

      <div className="relative mx-auto grid min-h-[100svh] max-w-[1440px] items-center gap-14 px-5 pb-20 pt-32 lg:grid-cols-[0.9fr_1.1fr] lg:px-8 lg:pb-24 lg:pt-36">
        <div className="relative z-10 max-w-3xl">
          <Reveal>
            <div className="hero-eyebrow mb-7 inline-flex items-center gap-3">
              <span className="relative flex h-2.5 w-2.5">
                <span className="absolute inline-flex h-full w-full animate-ping rounded-full bg-teal opacity-60" />
                <span className="relative inline-flex h-2.5 w-2.5 rounded-full bg-teal" />
              </span>
              SENTINEL / GRID INTELLIGENCE
            </div>
          </Reveal>

          <Reveal delay={70}>
            <h1 className="hero-title font-display font-bold tracking-[-0.055em] text-ink">
              Görmediği arızayı <span className="text-luminous">üretir.</span>
              <br />
              Tanımadığı şebekede <span className="text-luminous-mint">izini sürer.</span>
            </h1>
          </Reveal>

          <Reveal delay={140}>
            <p className="mt-7 max-w-2xl text-[16px] leading-8 text-[#a7bdca] md:text-[18px]">
              SENTINEL; sentetik arıza üretimini, graf sinir ağlarını ve elektrik şebekesi fiziğini
              tek bir açıklanabilir teşhis katmanında buluşturur. Operatöre yalnız alarmı değil,
              <span className="text-ink"> olası kaynağı ve belirsizliği</span> de gösterir.
            </p>
          </Reveal>

          <Reveal delay={210}>
            <div className="mt-9 flex flex-wrap gap-3.5">
              <a href="#demo" className="btn-primary hero-cta">
                <span>Gerçek modeli izle</span>
                <span aria-hidden>↗</span>
              </a>
              <a href="#mimari" className="btn-ghost hero-secondary-cta">
                Sistem mimarisini keşfet
              </a>
            </div>
          </Reveal>

          <Reveal delay={280}>
            <div className="mt-9 flex flex-wrap gap-x-6 gap-y-3 text-[12px] font-medium uppercase tracking-[0.12em] text-[#8eabb9]">
              <TrustItem label="Fizik-bilgili" />
              <TrustItem label="Topoloji farkında" />
              <TrustItem label="Belirsizlik ölçümlü" />
            </div>
          </Reveal>

          <Reveal delay={350}>
            <div className="mt-10 grid max-w-xl grid-cols-3 border-y border-white/10 py-5">
              <HeroMetric value="33" label="IEEE düğümü" />
              <HeroMetric value="5" label="Arıza durumu" />
              <HeroMetric value="2" label="Şebeke topolojisi" />
            </div>
          </Reveal>
        </div>

        <Reveal delay={180} className="relative z-10 min-w-0 lg:pl-4">
          <div className="hero-console-wrap relative mx-auto max-w-[760px]">
            <div className="hero-console relative overflow-hidden rounded-[28px]">
              <div className="flex flex-wrap items-center justify-between gap-3 border-b border-white/10 px-5 py-4">
                <div className="flex items-center gap-3">
                  <span className="flex gap-1.5" aria-hidden>
                    <i className="h-1.5 w-1.5 rounded-full bg-crit/70" />
                    <i className="h-1.5 w-1.5 rounded-full bg-warn/70" />
                    <i className="h-1.5 w-1.5 rounded-full bg-teal/80" />
                  </span>
                  <div>
                    <div className="font-mono text-[9.5px] font-semibold uppercase tracking-[0.22em] text-sky">Digital Twin / IEEE 33</div>
                    <div className="mt-0.5 text-[10px] text-muted">Topoloji farkında arıza konumlandırma</div>
                  </div>
                </div>
                <div className="flex items-center gap-2 rounded-full border border-ok/25 bg-ok/10 px-3 py-1 text-[10px] font-semibold uppercase tracking-[0.14em] text-ok">
                  <span className="h-1.5 w-1.5 rounded-full bg-ok status-blip" />
                  Model hazır
                </div>
              </div>

              <div className="relative min-h-[390px] overflow-hidden p-2 sm:min-h-[460px] sm:p-4">
                <div className="hero-console-grid pointer-events-none absolute inset-0" aria-hidden />
                <svg viewBox="0 0 940 620" className="relative w-full" role="img" aria-label="IEEE 33-bus dijital ikiz topoloji görünümü">
                  {EDGES.map((edge) => {
                    const from = nodeMap.get(edge.from)!;
                    const to = nodeMap.get(edge.to)!;
                    return (
                      <g key={`${edge.from}-${edge.to}`}>
                        <line x1={from.x} y1={from.y} x2={to.x} y2={to.y} stroke="rgba(87,214,255,0.2)" strokeWidth="1.5" />
                        <line x1={from.x} y1={from.y} x2={to.x} y2={to.y} stroke="#8FE9FF" strokeWidth="1.5" className="edge-flow-slow" opacity="0.48" />
                      </g>
                    );
                  })}

                  <path d={pathD} fill="none" stroke="#FF9E47" strokeWidth="2.8" className="fault-path" opacity="0.92" />

                  {NODES.map((node) => {
                    const isFault = node.id === HERO_FAULT_NODE;
                    return (
                      <g
                        key={node.id}
                        onMouseEnter={() => setHover(node.id)}
                        onMouseLeave={() => setHover(null)}
                        style={{ cursor: "pointer" }}
                      >
                        {isFault && (
                          <>
                            <circle cx={node.x} cy={node.y} r="18" fill="none" stroke="#FF5B4D" strokeWidth="1.5" className="fault-ring" />
                            <circle cx={node.x} cy={node.y} r="18" fill="none" stroke="#FFB24A" strokeWidth="1.2" className="fault-ring delay-1" />
                          </>
                        )}
                        <circle
                          cx={node.x}
                          cy={node.y}
                          r={isFault ? 8.5 : node.kind === "trafo" ? 9 : 5.5}
                          fill={isFault ? "#FF5B4D" : node.kind === "trafo" ? "rgba(111,255,210,0.18)" : "rgba(71,215,255,0.13)"}
                          stroke={isFault ? "#FFB24A" : node.kind === "trafo" ? "#6FFFD2" : "#47D7FF"}
                          strokeWidth={isFault ? 2.2 : 1.4}
                          className={isFault ? "" : "node-pulse"}
                        />
                        {node.sensor && !isFault && <circle cx={node.x + 8} cy={node.y - 8} r="2.2" fill="#6FFFD2" opacity="0.88" />}
                      </g>
                    );
                  })}
                </svg>

                <div className="hero-diagnostic absolute right-3 top-3 w-[min(240px,62%)] rounded-2xl p-4 sm:right-5 sm:top-5">
                  <div className="flex items-center justify-between gap-2">
                    <span className="label-caps !text-[9px]">Gerçek TopoFault Kaydı</span>
                    <DemoBadge text="Doğrulandı" />
                  </div>
                  <div className="mt-4 grid grid-cols-2 gap-3">
                    <ConsoleMetric label="Tahmin" value={String(ACTIVE_FAULT.predicted)} tone="text-crit" />
                    <ConsoleMetric label="Gerçek" value={String(ACTIVE_FAULT.node)} tone="text-ok" />
                    <ConsoleMetric
                      label="Güven"
                      value={`%${ACTIVE_FAULT.confidence.toFixed(1).replace(".", ",")}`}
                      tone="text-teal"
                    />
                    <ConsoleMetric
                      label="Hop"
                      value={ACTIVE_FAULT.predicted === ACTIVE_FAULT.node ? "0" : "1"}
                      tone="text-ink"
                    />
                  </div>
                  <div className="mt-3 border-t border-white/10 pt-3 text-[11px] text-muted">
                    {ACTIVE_FAULT.type}{" "}
                    <span className="float-right font-semibold text-ok">
                      {ACTIVE_FAULT.predicted === ACTIVE_FAULT.node ? "Tam isabet" : "Komşu düğüm"}
                    </span>
                  </div>
                </div>

                {hovered && (
                  <div className="pointer-events-none absolute bottom-4 left-4 rounded-xl border border-white/10 bg-[#06111f]/90 px-3 py-2 text-[11px] shadow-2xl backdrop-blur-xl">
                    <span className="font-semibold text-sky">Düğüm {hovered.id}</span>
                    <span className="mx-2 text-white/25">/</span>
                    <span className={hovered.id === HERO_FAULT_NODE ? "text-crit" : "text-muted"}>
                      {hovered.id === HERO_FAULT_NODE ? "Model adayı" : hovered.sensor ? "Sensör görünür" : "Sensörsüz"}
                    </span>
                  </div>
                )}
              </div>

              <div className="grid grid-cols-3 border-t border-white/10 bg-black/15 px-4 py-3 text-center">
                <ConsoleFooter label="Girdi" value="SCADA + PMU" />
                <ConsoleFooter label="Çekirdek" value="GRU · GATv2" />
                <ConsoleFooter label="Çıktı" value="Tür · Konum · σ" />
              </div>
            </div>
          </div>
        </Reveal>
      </div>

      <a href="#demo" className="hero-scroll-cue absolute bottom-6 left-1/2 z-20 hidden -translate-x-1/2 items-center gap-2 text-[10px] font-semibold uppercase tracking-[0.2em] text-muted md:flex">
        Canlı kanıta geç
        <span aria-hidden>↓</span>
      </a>
    </section>
  );
}

function TrustItem({ label }: { label: string }) {
  return (
    <span className="inline-flex items-center gap-2">
      <i className="h-1.5 w-1.5 rounded-full bg-teal shadow-[0_0_12px_rgba(111,255,210,0.8)]" />
      {label}
    </span>
  );
}

function HeroMetric({ value, label }: { value: string; label: string }) {
  return (
    <div className="border-r border-white/10 px-3 first:pl-0 last:border-r-0">
      <div className="font-display text-2xl font-semibold text-ink md:text-3xl">{value}</div>
      <div className="mt-1 text-[10px] uppercase tracking-[0.12em] text-muted md:text-[11px]">{label}</div>
    </div>
  );
}

function ConsoleMetric({ label, value, tone }: { label: string; value: string; tone: string }) {
  return (
    <div>
      <div className="text-[8.5px] uppercase tracking-[0.16em] text-muted">{label}</div>
      <div className={`mt-0.5 font-mono text-lg font-semibold ${tone}`}>{value}</div>
    </div>
  );
}

function ConsoleFooter({ label, value }: { label: string; value: string }) {
  return (
    <div className="border-r border-white/10 px-2 last:border-r-0">
      <div className="text-[8.5px] uppercase tracking-[0.14em] text-muted">{label}</div>
      <div className="mt-1 text-[10.5px] font-medium text-sky">{value}</div>
    </div>
  );
}
