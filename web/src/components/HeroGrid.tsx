import { useMemo, useState } from "react";
import { EDGES, FAULT_NODE, FAULT_PATH, NODES, TECH_TAGS, mulberry32 } from "../data/mockData";
import { DemoBadge, Reveal } from "./ui";

/** Hero: sol metin + sağda IEEE 33-bus esintili canlı şebeke haritası. */
export default function HeroGrid() {
  const [hover, setHover] = useState<number | null>(null);
  const nodeMap = useMemo(() => new Map(NODES.map((n) => [n.id, n])), []);
  const hovered = hover ? nodeMap.get(hover) : null;

  const particles = useMemo(() => {
    const r = mulberry32(5);
    return Array.from({ length: 26 }, (_, i) => ({
      x: r() * 100,
      y: r() * 100,
      s: 1 + r() * 2,
      d: r() * 5,
      key: i,
    }));
  }, []);

  const pathD = useMemo(() => {
    const pts = FAULT_PATH.map((id) => nodeMap.get(id)!);
    return pts.map((p, i) => `${i === 0 ? "M" : "L"}${p.x},${p.y}`).join(" ");
  }, [nodeMap]);

  return (
    <section id="genel-bakis" className="relative overflow-hidden pt-28 md:pt-32">
      <div className="bg-gridlines pointer-events-none absolute inset-0" aria-hidden />
      {/* düşük opaklıklı veri parçacıkları */}
      <div className="pointer-events-none absolute inset-0" aria-hidden>
        {particles.map((p) => (
          <span
            key={p.key}
            className="particle absolute rounded-full bg-primary/40"
            style={{ left: `${p.x}%`, top: `${p.y}%`, width: p.s, height: p.s, animationDelay: `${p.d}s` }}
          />
        ))}
      </div>

      <div className="relative mx-auto grid max-w-7xl items-center gap-12 px-5 pb-20 lg:grid-cols-[1.02fr_1.2fr]">
        {/* SOL */}
        <div>
          <Reveal>
            <div className="chip mb-6">
              <span className="h-1.5 w-1.5 rounded-full bg-teal status-blip" />
              Fizik-Bilgili Yapay Zekâ ile Akıllı Şebeke Güvenliği
            </div>
          </Reveal>
          <Reveal delay={80}>
            <h1 className="font-['Manrope'] text-4xl font-extrabold leading-[1.12] tracking-tight md:text-[54px]">
              Görmediği arızayı <span className="text-primary">üretir.</span>
              <br />
              Hiç tanımadığı şebekede <span className="text-teal">bulur.</span>
            </h1>
          </Reveal>
          <Reveal delay={160}>
            <p className="mt-6 max-w-xl text-[15.5px] leading-relaxed text-muted">
              SENTINEL; sentetik veri üretimi, graf sinir ağları ve elektrik şebekesi fizik
              kurallarını birleştirerek arızaları gerçek zamanlı olarak teşhis eder ve konumlandırır.
            </p>
          </Reveal>
          <Reveal delay={240}>
            <div className="mt-8 flex flex-wrap gap-3.5">
              <a href="#canli-panel" className="btn-primary">Canlı Paneli İncele</a>
              <a href="#mimari" className="btn-ghost">Sistem Mimarisini Gör</a>
            </div>
          </Reveal>
          <Reveal delay={320}>
            <div className="mt-9 flex flex-wrap gap-2">
              {TECH_TAGS.map((t) => (
                <span key={t} className="chip">{t}</span>
              ))}
            </div>
          </Reveal>
        </div>

        {/* SAĞ: şebeke haritası */}
        <Reveal delay={200}>
          <div className="panel relative overflow-hidden p-3">
            <div className="pointer-events-none absolute inset-0 bg-[radial-gradient(600px_300px_at_70%_20%,rgba(32,200,246,0.07),transparent_65%)]" aria-hidden />
            <svg viewBox="0 0 940 620" className="w-full" role="img" aria-label="Radyal dağıtım şebekesi görselleştirmesi">
              {/* hatlar */}
              {EDGES.map((e) => {
                const a = nodeMap.get(e.from)!;
                const b = nodeMap.get(e.to)!;
                return (
                  <g key={`${e.from}-${e.to}`}>
                    <line x1={a.x} y1={a.y} x2={b.x} y2={b.y} stroke="rgba(32,200,246,0.28)" strokeWidth="1.4" />
                    <line x1={a.x} y1={a.y} x2={b.x} y2={b.y} stroke="#83E6FF" strokeWidth="1.6" className="edge-flow-slow" opacity="0.5" />
                  </g>
                );
              })}
              {/* arıza yolu */}
              <path d={pathD} fill="none" stroke="#FF8A32" strokeWidth="2.4" className="fault-path" opacity="0.9" />

              {/* düğümler */}
              {NODES.map((n) => {
                const isFault = n.id === FAULT_NODE;
                return (
                  <g
                    key={n.id}
                    onMouseEnter={() => setHover(n.id)}
                    onMouseLeave={() => setHover(null)}
                    style={{ cursor: "pointer" }}
                  >
                    {isFault && (
                      <>
                        <circle cx={n.x} cy={n.y} r="17" fill="none" stroke="#FF4E3D" strokeWidth="1.4" className="fault-ring" />
                        <circle cx={n.x} cy={n.y} r="17" fill="none" stroke="#FF8A32" strokeWidth="1.2" className="fault-ring delay-1" />
                        <circle cx={n.x} cy={n.y} r="17" fill="none" stroke="#FF4E3D" strokeWidth="1" className="fault-ring delay-2" />
                      </>
                    )}
                    <circle
                      cx={n.x}
                      cy={n.y}
                      r={isFault ? 8 : n.kind === "trafo" ? 9 : 5.5}
                      fill={isFault ? "#FF4E3D" : n.kind === "trafo" ? "rgba(25,227,208,0.2)" : "rgba(32,200,246,0.16)"}
                      stroke={isFault ? "#FF8A32" : n.kind === "trafo" ? "#19E3D0" : "#20C8F6"}
                      strokeWidth={isFault ? 2 : 1.4}
                      className={isFault ? "" : "node-pulse"}
                    />
                    {n.sensor && !isFault && (
                      <circle cx={n.x + 8} cy={n.y - 8} r="2.2" fill="#19E3D0" opacity="0.9" />
                    )}
                    {n.kind === "trafo" && (
                      <text x={n.x} y={n.y - 15} textAnchor="middle" fill="#7F9BAB" fontSize="10">TM-01</text>
                    )}
                  </g>
                );
              })}
            </svg>

            {/* teşhis kartı: dar ekranda akışta, sm ve üstünde harita üstünde */}
            <div className="mt-3 rounded-xl border border-crit/30 bg-bg2/90 p-3.5 backdrop-blur-md sm:absolute sm:right-4 sm:top-4 sm:mt-0 sm:w-56">
              <div className="flex items-center justify-between">
                <span className="label-caps !text-[10px]">Arıza Teşhisi</span>
                <DemoBadge text="Demo senaryosu" />
              </div>
              <div className="mt-2.5 space-y-1.5 text-[12.5px]">
                <Row k="Tahmin Güveni" v="%92,7" tone="text-teal" />
                <Row k="Arıza Türü" v="Faz-Toprak K.D." tone="text-crit" />
                <Row k="Tahmini Düğüm" v="14" />
                <Row k="Şiddet" v="Yüksek" tone="text-warn" />
              </div>
            </div>

            {/* hover bilgi kartı */}
            {hovered && (
              <div
                className="pointer-events-none absolute z-10 w-44 rounded-lg border border-edge bg-bg2/95 p-2.5 text-[11.5px] backdrop-blur-md"
                style={{
                  left: `min(max(${(hovered.x / 940) * 100}%, 8%), 74%)`,
                  top: `min(max(${(hovered.y / 620) * 100 - 6}%, 4%), 70%)`,
                }}
              >
                <div className="mb-1 flex items-center justify-between font-semibold text-sky">
                  <span>Düğüm {hovered.id}</span>
                  <span className={hovered.id === FAULT_NODE ? "text-crit" : "text-ok"}>
                    {hovered.id === FAULT_NODE ? "ARIZA" : "Normal"}
                  </span>
                </div>
                <div className="space-y-0.5 text-muted">
                  <div>Gerilim: {hovered.v.toLocaleString("tr-TR")} pu</div>
                  <div>Sensör: {hovered.sensor ? "Var" : "Yok"}</div>
                  <div>Arıza olasılığı: %{(hovered.prob * 100).toLocaleString("tr-TR", { maximumFractionDigits: 1 })}</div>
                </div>
              </div>
            )}
          </div>
        </Reveal>
      </div>
    </section>
  );
}

function Row({ k, v, tone = "text-ink" }: { k: string; v: string; tone?: string }) {
  return (
    <div className="flex items-center justify-between">
      <span className="text-muted">{k}</span>
      <span className={`font-semibold ${tone}`}>{v}</span>
    </div>
  );
}
