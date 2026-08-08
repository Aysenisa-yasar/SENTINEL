import { useMemo } from "react";
import { mulberry32 } from "../data/mockData";
import { GraphIcon } from "./icons";
import { Reveal, SectionHeader } from "./ui";

const INPUTS = ["Düğüm Özellikleri", "Kenar Özellikleri", "Zaman Penceresi", "Sensör Maskesi"];
// teknik model adları (GRU, GATv2, Physics-Informed Loss) İngilizce kalır
const FLOW = ["Düğüm Özellikleri", "GRU Temporal Encoder", "GATv2 Layers", "Physics-Informed Loss"];
const OUTPUTS = ["Arıza Düğümü", "Arıza Türü", "Şiddet", "Belirsizlik"];

/** TopoFault: model akışı + fizik kaybı kartı + attention'lı GNN görselleştirmesi. */
export default function TopoFaultSection() {
  return (
    <section id="topofault" className="relative py-24">
      <div className="bg-gridlines pointer-events-none absolute inset-0" aria-hidden />
      <div className="relative mx-auto max-w-7xl px-5">
        <SectionHeader
          tag="04 / TopoFault · Teşhis"
          title="Şebeke fiziğini bilen grafik zekâsı."
          desc="Şebekeyi graf olarak modeller; GRU zamansal kodlayıcı ve GATv2 dikkat katmanları, Kirchhoff temelli fizik kaybıyla birlikte arızanın düğümünü, türünü ve şiddetini tahmin eder."
        />

        <div className="grid gap-5 lg:grid-cols-[1.1fr_1fr]">
          {/* SOL: akış + matematik */}
          <div className="space-y-5">
            <Reveal className="panel p-5">
              <div className="label-caps mb-4">Model Akışı</div>
              <div className="mb-4 flex flex-wrap gap-2">
                {INPUTS.map((x) => (
                  <span key={x} className="chip !border-teal/30 !text-teal">{x}</span>
                ))}
              </div>
              <div className="space-y-2.5">
                {FLOW.map((f, i) => (
                  <div key={f} className="flex items-center gap-3">
                    <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg border border-primary/40 bg-primary/10 font-['Manrope'] text-xs font-bold text-primary">
                      {i + 1}
                    </div>
                    <div className="panel-hover flex-1 rounded-xl border border-edge bg-bg2/60 px-4 py-2.5 text-[13px] font-medium">
                      {f}
                    </div>
                  </div>
                ))}
                <div className="ml-4 h-4 w-px bg-primary/40" aria-hidden />
                <div className="flex flex-wrap gap-2">
                  {OUTPUTS.map((o) => (
                    <span key={o} className="chip !border-warn/40 !text-warn">{o}</span>
                  ))}
                </div>
              </div>
            </Reveal>

            <Reveal delay={120} className="panel border-primary/30 p-5">
              <div className="label-caps mb-3">Fizik-Bilgili Kayıp Fonksiyonu</div>
              <div className="rounded-xl border border-edge bg-bg2/80 px-5 py-4 text-center font-serif text-lg tracking-wide text-sky md:text-xl">
                L<sub className="text-xs">total</sub> = L<sub className="text-xs">data</sub> + λ₁L
                <sub className="text-xs">physics</sub> + λ₂L<sub className="text-xs">topology</sub>
              </div>
              <dl className="mt-4 space-y-2 text-[12.5px]">
                <div className="flex gap-3">
                  <dt className="w-20 shrink-0 font-mono text-primary">L_data</dt>
                  <dd className="text-muted">Tahmin hatası (tür, konum, şiddet)</dd>
                </div>
                <div className="flex gap-3">
                  <dt className="w-20 shrink-0 font-mono text-primary">L_physics</dt>
                  <dd className="text-muted">Kirchhoff ve güç dengesi ihlali</dd>
                </div>
                <div className="flex gap-3">
                  <dt className="w-20 shrink-0 font-mono text-primary">L_topology</dt>
                  <dd className="text-muted">Graf komşuluğu ve konum tutarlılığı</dd>
                </div>
              </dl>
            </Reveal>
          </div>

          {/* SAĞ: GNN görselleştirmesi */}
          <Reveal delay={200}>
            <div className="panel h-full p-5">
              <div className="mb-2 flex items-center gap-2.5">
                <GraphIcon className="h-5 w-5 text-teal" />
                <span className="label-caps">GATv2 Dikkat Katmanları</span>
              </div>
              <p className="mb-3 text-[11.5px] text-muted">
                Bağlantı kalınlığı dikkat (attention) ağırlığını temsil eder; sinyal katmanlar boyunca ilerler.
              </p>
              <GnnViz />
            </div>
          </Reveal>
        </div>
      </div>
    </section>
  );
}

function GnnViz() {
  const layers = 4;
  const perLayer = 6;
  const { nodes, links } = useMemo(() => {
    const r = mulberry32(31);
    const nodes: { x: number; y: number; l: number; i: number }[] = [];
    for (let l = 0; l < layers; l++) {
      for (let i = 0; i < perLayer; i++) {
        nodes.push({
          l,
          i,
          x: 70 + l * 150,
          y: 60 + i * 62 + (l % 2 ? 14 : 0),
        });
      }
    }
    const links: { x1: number; y1: number; x2: number; y2: number; w: number; hot: boolean }[] = [];
    for (let l = 0; l < layers - 1; l++) {
      for (let i = 0; i < perLayer; i++) {
        const from = nodes[l * perLayer + i];
        const targets = [i, (i + 1) % perLayer, (i + perLayer - 1) % perLayer];
        targets.forEach((t) => {
          const to = nodes[(l + 1) * perLayer + t];
          const w = 0.4 + r() * 2.4;
          links.push({ x1: from.x, y1: from.y, x2: to.x, y2: to.y, w, hot: w > 2.2 });
        });
      }
    }
    return { nodes, links };
  }, []);

  return (
    <svg viewBox="0 0 590 440" className="w-full" role="img" aria-label="Graf sinir ağı dikkat katmanları görselleştirmesi">
      {["Girdi", "GRU", "GATv2-1", "GATv2-2"].map((t, l) => (
        <text key={t} x={70 + l * 150} y={26} textAnchor="middle" fill="#7F9BAB" fontSize="11" fontWeight="600">
          {t}
        </text>
      ))}
      {links.map((k, i) => (
        <g key={i}>
          <line x1={k.x1} y1={k.y1} x2={k.x2} y2={k.y2} stroke={k.hot ? "rgba(25,227,208,0.5)" : "rgba(32,200,246,0.18)"} strokeWidth={k.w} />
          {k.hot && (
            <line x1={k.x1} y1={k.y1} x2={k.x2} y2={k.y2} stroke="#19E3D0" strokeWidth="1.4" className="edge-flow" opacity="0.7" />
          )}
        </g>
      ))}
      {nodes.map((n, i) => (
        <g key={i}>
          <circle
            cx={n.x}
            cy={n.y}
            r={n.l === layers - 1 && n.i === 2 ? 11 : 8}
            fill={n.l === layers - 1 && n.i === 2 ? "rgba(255,138,50,0.25)" : "rgba(32,200,246,0.14)"}
            stroke={n.l === layers - 1 && n.i === 2 ? "#FF8A32" : "#20C8F6"}
            strokeWidth="1.5"
            className="node-pulse"
            style={{ animationDelay: `${(n.l * 0.3 + n.i * 0.12).toFixed(2)}s` }}
          />
          {n.l === layers - 1 && n.i === 2 && (
            <text x={n.x + 18} y={n.y + 4} fill="#FF8A32" fontSize="10.5" fontWeight="600">
              arıza düğümü
            </text>
          )}
        </g>
      ))}
    </svg>
  );
}
