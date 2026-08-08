import { useCallback, useMemo, useRef, useState } from "react";
import { EDGES, FAULT_NODE, FAULT_PATH, NODES } from "../data/mockData";
import { TransformerIcon } from "./icons";

interface Props {
  selected: number | null;
  onSelect: (id: number | null) => void;
}

const VB_W = 940;
const VB_H = 620;

/** İnteraktif IEEE 33-bus topoloji haritası: sürükleme, yakınlaştırma, katmanlar. */
export default function GridTopology({ selected, onSelect }: Props) {
  const [pos, setPos] = useState<Record<number, { x: number; y: number }>>(() =>
    Object.fromEntries(NODES.map((n) => [n.id, { x: n.x, y: n.y }])),
  );
  const [zoom, setZoom] = useState(1);
  const [showSensors, setShowSensors] = useState(true);
  const [showPath, setShowPath] = useState(true);
  const [showResidual, setShowResidual] = useState(false);
  const [hover, setHover] = useState<number | null>(null);

  const svgRef = useRef<SVGSVGElement | null>(null);
  const drag = useRef<{ id: number; moved: boolean; startX: number; startY: number } | null>(null);

  const nodeMap = useMemo(() => new Map(NODES.map((n) => [n.id, n])), []);

  // CTM tabanlı dönüşüm: preserveAspectRatio letterbox ofsetini de doğru çevirir
  const toSvg = useCallback((clientX: number, clientY: number) => {
    const svg = svgRef.current!;
    const ctm = svg.getScreenCTM();
    if (!ctm) return { x: 0, y: 0 };
    const p = new DOMPoint(clientX, clientY).matrixTransform(ctm.inverse());
    return { x: p.x, y: p.y };
  }, []);

  const onPointerMove = useCallback(
    (e: React.PointerEvent) => {
      if (!drag.current) return;
      // tıklama/sürükleme ayrımı: ~5px eşik altı hareket tıklama sayılır
      if (!drag.current.moved) {
        const dx = e.clientX - drag.current.startX;
        const dy = e.clientY - drag.current.startY;
        if (dx * dx + dy * dy < 25) return;
      }
      const { x, y } = toSvg(e.clientX, e.clientY);
      const cx = VB_W / 2;
      const cy = VB_H / 2;
      // zoom dönüşümünü geri al (grup merkez etrafında ölçekleniyor)
      const gx = (x - cx) / zoom + cx;
      const gy = (y - cy) / zoom + cy;
      drag.current.moved = true;
      const id = drag.current.id;
      setPos((p) => ({ ...p, [id]: { x: Math.max(20, Math.min(VB_W - 20, gx)), y: Math.max(20, Math.min(VB_H - 20, gy)) } }));
    },
    [toSvg, zoom],
  );

  const endDrag = useCallback(
    (e: React.PointerEvent) => {
      if (!drag.current) return;
      const { id, moved } = drag.current;
      drag.current = null;
      (e.currentTarget as SVGSVGElement).releasePointerCapture?.(e.pointerId);
      if (!moved) onSelect(selected === id ? null : id);
    },
    [onSelect, selected],
  );

  const pathD = useMemo(() => {
    if (!showPath) return "";
    return FAULT_PATH.map((id, i) => {
      const p = pos[id];
      return `${i === 0 ? "M" : "L"}${p.x},${p.y}`;
    }).join(" ");
  }, [pos, showPath]);

  const hovered = hover != null ? nodeMap.get(hover) : null;

  return (
    <div className="panel relative flex h-full flex-col overflow-hidden">
      {/* başlık + kontroller */}
      <div className="flex flex-wrap items-center justify-between gap-2 border-b border-edge px-4 py-2.5">
        <div className="flex items-center gap-2">
          <span className="label-caps">Topoloji Haritası</span>
          <span className="text-[11px] text-muted">IEEE 33-bus · OG Şebeke</span>
        </div>
        <div className="flex items-center gap-1.5">
          <MapBtn label="Yakınlaştır" onClick={() => setZoom((z) => Math.min(1.8, z + 0.2))}>+</MapBtn>
          <MapBtn label="Uzaklaştır" onClick={() => setZoom((z) => Math.max(0.6, z - 0.2))}>−</MapBtn>
          <MapBtn label="Sıfırla" onClick={() => { setZoom(1); setPos(Object.fromEntries(NODES.map((n) => [n.id, { x: n.x, y: n.y }]))); }}>⟲</MapBtn>
          <Toggle on={showSensors} set={setShowSensors} label="Sensörler" />
          <Toggle on={showPath} set={setShowPath} label="Arıza Yolu" />
          <Toggle on={showResidual} set={setShowResidual} label="Fizik Residüeli" />
        </div>
      </div>

      <div className="relative flex-1">
        <svg
          ref={svgRef}
          viewBox={`0 0 ${VB_W} ${VB_H}`}
          className="h-full w-full touch-none select-none"
          onPointerMove={onPointerMove}
          onPointerUp={endDrag}
          onPointerLeave={() => { drag.current = null; setHover(null); }}
          role="application"
          aria-label="İnteraktif şebeke topolojisi. Düğümler sürüklenebilir, tıklanınca detay açılır."
        >
          <g transform={`translate(${VB_W / 2} ${VB_H / 2}) scale(${zoom}) translate(${-VB_W / 2} ${-VB_H / 2})`}>
            {/* hatlar */}
            {EDGES.map((e) => {
              const a = pos[e.from];
              const b = pos[e.to];
              return (
                <g key={`${e.from}-${e.to}`}>
                  <line x1={a.x} y1={a.y} x2={b.x} y2={b.y} stroke="rgba(32,200,246,0.3)" strokeWidth="1.5" />
                  <line x1={a.x} y1={a.y} x2={b.x} y2={b.y} stroke="#83E6FF" strokeWidth="1.7" className="edge-flow" opacity="0.45" />
                </g>
              );
            })}

            {showPath && <path d={pathD} fill="none" stroke="#FF8A32" strokeWidth="2.6" className="fault-path" opacity="0.95" />}

            {/* residüel ısı katmanı */}
            {showResidual &&
              NODES.map((n) => (
                <circle
                  key={`res-${n.id}`}
                  cx={pos[n.id].x}
                  cy={pos[n.id].y}
                  r={6 + n.residual * 4.5}
                  fill={n.residual > 3 ? "rgba(255,78,61,0.16)" : "rgba(255,138,50,0.10)"}
                  stroke={n.residual > 3 ? "rgba(255,78,61,0.5)" : "rgba(255,138,50,0.25)"}
                  strokeWidth="1"
                />
              ))}

            {/* düğümler */}
            {NODES.map((n) => {
              const p = pos[n.id];
              const isFault = n.id === FAULT_NODE;
              const isSel = selected === n.id;
              return (
                <g
                  key={n.id}
                  style={{ cursor: "grab" }}
                  tabIndex={0}
                  role="button"
                  aria-pressed={isSel}
                  aria-label={`Düğüm ${n.id}${isFault ? ", arıza şüphesi" : ""}${n.sensor ? ", sensörlü" : ""} — detay için Enter`}
                  className="focus:outline-none [&:focus-visible>.focus-ring]:opacity-100"
                  onKeyDown={(e) => {
                    if (e.key === "Enter" || e.key === " ") {
                      e.preventDefault();
                      onSelect(selected === n.id ? null : n.id);
                    }
                  }}
                  onPointerDown={(e) => {
                    if (e.button !== 0) return;
                    e.preventDefault();
                    drag.current = { id: n.id, moved: false, startX: e.clientX, startY: e.clientY };
                    svgRef.current?.setPointerCapture?.(e.pointerId);
                  }}
                  onMouseEnter={() => setHover(n.id)}
                  onMouseLeave={() => setHover(null)}
                >
                  <circle cx={p.x} cy={p.y} r="18" fill="transparent" pointerEvents="all" />
                  <circle
                    cx={p.x}
                    cy={p.y}
                    r="15"
                    fill="none"
                    stroke="#83E6FF"
                    strokeWidth="1.6"
                    className="focus-ring opacity-0 transition-opacity"
                  />
                  {isFault && (
                    <>
                      <circle cx={p.x} cy={p.y} r="18" fill="none" stroke="#FF4E3D" strokeWidth="1.5" className="fault-ring" />
                      <circle cx={p.x} cy={p.y} r="18" fill="none" stroke="#FF8A32" strokeWidth="1.2" className="fault-ring delay-1" />
                    </>
                  )}
                  {isSel && <circle cx={p.x} cy={p.y} r="14" fill="none" stroke="#19E3D0" strokeWidth="1.8" strokeDasharray="4 3" />}

                  {n.kind === "trafo" ? (
                    <g transform={`translate(${p.x - 11}, ${p.y - 11})`}>
                      <rect width="22" height="22" rx="5" fill="rgba(25,227,208,0.14)" stroke="#19E3D0" strokeWidth="1.5" />
                      <circle cx="8.5" cy="11" r="4.2" fill="none" stroke="#19E3D0" strokeWidth="1.2" />
                      <circle cx="13.5" cy="11" r="4.2" fill="none" stroke="#19E3D0" strokeWidth="1.2" />
                    </g>
                  ) : (
                    <circle
                      cx={p.x}
                      cy={p.y}
                      r={isFault ? 8.5 : 6}
                      fill={isFault ? "#FF4E3D" : n.sensor && showSensors ? "rgba(25,227,208,0.22)" : "rgba(32,200,246,0.16)"}
                      stroke={isFault ? "#FF8A32" : n.sensor && showSensors ? "#19E3D0" : "#20C8F6"}
                      strokeWidth={isFault ? 2 : 1.5}
                      className={isFault ? "" : "node-pulse"}
                    />
                  )}

                  {showSensors && n.sensor && !isFault && n.kind !== "trafo" && (
                    <circle cx={p.x + 8.5} cy={p.y - 8.5} r="2.4" fill="#19E3D0" />
                  )}
                  <text x={p.x} y={p.y + (n.kind === "trafo" ? 24 : 19)} textAnchor="middle" fill="#7F9BAB" fontSize="9.5">
                    {n.id}
                  </text>
                </g>
              );
            })}
          </g>
        </svg>

        {/* hover ipucu */}
        {hovered && (
          <div className="pointer-events-none absolute left-3 top-3 rounded-lg border border-edge bg-bg2/95 px-3 py-2 text-[11.5px] backdrop-blur-md">
            <span className="font-semibold text-sky">Düğüm {hovered.id}</span>
            <span className="mx-2 text-muted">·</span>
            <span className="text-muted">{hovered.v.toLocaleString("tr-TR")} pu</span>
            <span className="mx-2 text-muted">·</span>
            <span className={hovered.id === FAULT_NODE ? "text-crit" : "text-ok"}>
              {hovered.id === FAULT_NODE ? "Arıza şüphesi" : "Normal"}
            </span>
          </div>
        )}

        {/* lejant */}
        <div className="pointer-events-none absolute bottom-3 left-3 flex flex-wrap gap-3 rounded-lg border border-edge bg-bg2/85 px-3 py-1.5 text-[10.5px] text-muted backdrop-blur-md">
          <span className="flex items-center gap-1.5"><TransformerIcon className="h-3.5 w-3.5 text-teal" /> Trafo</span>
          <span className="flex items-center gap-1.5"><i className="h-2 w-2 rounded-full border border-primary bg-primary/20" /> Düğüm</span>
          <span className="flex items-center gap-1.5"><i className="h-2 w-2 rounded-full bg-teal" /> Sensör</span>
          <span className="flex items-center gap-1.5"><i className="h-2 w-2 rounded-full bg-crit" /> Arıza</span>
        </div>
      </div>
    </div>
  );
}

function MapBtn({ children, label, onClick }: { children: React.ReactNode; label: string; onClick: () => void }) {
  return (
    <button
      onClick={onClick}
      title={label}
      aria-label={label}
      className="h-11 w-11 rounded-lg border border-edge bg-bg2/70 text-sm text-sky transition-colors hover:border-primary/50 hover:bg-primary/15 md:h-8 md:w-8"
    >
      {children}
    </button>
  );
}

function Toggle({ on, set, label }: { on: boolean; set: (fn: (v: boolean) => boolean) => void; label: string }) {
  return (
    <button
      onClick={() => set((v) => !v)}
      aria-pressed={on}
      className={`min-h-11 rounded-lg border px-3 py-1 text-[10.5px] font-medium transition-all md:min-h-8 ${
        on ? "border-primary/50 bg-primary/15 text-sky" : "border-edge bg-bg2/60 text-muted hover:text-ink"
      }`}
    >
      {label}
    </button>
  );
}
