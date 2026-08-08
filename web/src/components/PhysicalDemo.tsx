import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import ReportButton from "./ReportButton";
import { Reveal, SectionHeader } from "./ui";

type DemoPhase = "loading" | "idle" | "scan" | "prediction" | "reveal" | "error";

interface TopologyNode {
  index: number;
  bus: number | string;
  label: string;
  kind: "source" | "bus";
}

interface Topology {
  id: string;
  label: string;
  n_nodes: number;
  nodes: TopologyNode[];
  edges: [number, number][];
}

interface TopologyCatalog {
  protocol: "sentinel.topology";
  schema: number;
  topologies: Record<string, Topology>;
}

interface Candidate {
  node: number;
  probability: number;
}

interface DemoEvent {
  protocol: "sentinel.demo";
  schema: number;
  event: "scan" | "prediction" | "wait" | "reveal" | "clear";
  topology?: string;
  n_nodes?: number;
  sensor_mask?: number[];
  duration?: number;
  seconds?: number;
  predicted_node?: number;
  true_node?: number;
  confidence?: number;
  uncertainty?: number;
  fault_type_tr?: string;
  top_k?: Candidate[];
  correct?: boolean;
  scenario_id?: string;
  seq?: number;
}

interface Point {
  x: number;
  y: number;
}

interface TopologyLayout {
  positions: Map<number, Point>;
  parents: Map<number, number | null>;
}

const VIEWBOX_W = 980;
const VIEWBOX_H = 600;
const PHASE_ORDER: Record<DemoPhase, number> = {
  loading: -1,
  error: -1,
  idle: 0,
  scan: 1,
  prediction: 2,
  reveal: 3,
};

const ASSET_ROOT = "/demo/";

function isDemoEvent(value: unknown): value is DemoEvent {
  if (!value || typeof value !== "object") return false;
  const event = value as Partial<DemoEvent>;
  return (
    event.protocol === "sentinel.demo" &&
    event.schema === 1 &&
    ["scan", "prediction", "wait", "reveal", "clear"].includes(event.event ?? "")
  );
}

function layoutTopology(topology: Topology): TopologyLayout {
  const adjacency = new Map<number, number[]>();
  topology.nodes.forEach((node) => adjacency.set(node.index, []));
  topology.edges.forEach(([a, b]) => {
    adjacency.get(a)?.push(b);
    adjacency.get(b)?.push(a);
  });
  adjacency.forEach((neighbors) => neighbors.sort((a, b) => a - b));

  const root = topology.nodes.find((node) => node.kind === "source")?.index ?? 0;
  const parents = new Map<number, number | null>([[root, null]]);
  const depths = new Map<number, number>([[root, 0]]);
  const queue = [root];

  while (queue.length) {
    const current = queue.shift()!;
    for (const neighbor of adjacency.get(current) ?? []) {
      if (parents.has(neighbor)) continue;
      parents.set(neighbor, current);
      depths.set(neighbor, (depths.get(current) ?? 0) + 1);
      queue.push(neighbor);
    }
  }

  // Beklenmedik kopuk bileşenler de güvenli ve görünür bir sıraya alınır.
  topology.nodes.forEach((node) => {
    if (!parents.has(node.index)) {
      parents.set(node.index, null);
      depths.set(node.index, 0);
    }
  });

  const children = new Map<number, number[]>();
  topology.nodes.forEach((node) => children.set(node.index, []));
  parents.forEach((parent, node) => {
    if (parent != null) children.get(parent)?.push(node);
  });
  children.forEach((nodes) => nodes.sort((a, b) => a - b));

  const ySlots = new Map<number, number>();
  let leafCursor = 0;
  const placeY = (node: number): number => {
    const descendants = children.get(node) ?? [];
    if (!descendants.length) {
      const slot = leafCursor++;
      ySlots.set(node, slot);
      return slot;
    }
    const childSlots = descendants.map(placeY);
    const slot = childSlots.reduce((sum, value) => sum + value, 0) / childSlots.length;
    ySlots.set(node, slot);
    return slot;
  };
  placeY(root);
  topology.nodes.forEach((node) => {
    if (!ySlots.has(node.index)) ySlots.set(node.index, leafCursor++);
  });

  const maxDepth = Math.max(1, ...depths.values());
  const maxSlot = Math.max(1, leafCursor - 1);
  const positions = new Map<number, Point>();
  topology.nodes.forEach((node) => {
    const depth = depths.get(node.index) ?? 0;
    const slot = ySlots.get(node.index) ?? 0;
    positions.set(node.index, {
      x: 68 + (depth / maxDepth) * (VIEWBOX_W - 136),
      y: 70 + (slot / maxSlot) * (VIEWBOX_H - 140),
    });
  });

  return { positions, parents };
}

function edgeKey(a: number, b: number) {
  return a < b ? `${a}-${b}` : `${b}-${a}`;
}

function formatPercent(value?: number, digits = 1) {
  if (value == null) return "—";
  return `%${(value * 100).toLocaleString("tr-TR", {
    minimumFractionDigits: digits,
    maximumFractionDigits: digits,
  })}`;
}

function formatUncertainty(value?: number) {
  if (value == null) return "—";
  return `±${(value * 100).toLocaleString("tr-TR", {
    minimumFractionDigits: 1,
    maximumFractionDigits: 1,
  })}%`;
}

/** Canonical Python/MATLAB olay akışını donanım gerektirmeden tarayıcıda oynatır. */
export default function PhysicalDemo() {
  const [phase, setPhase] = useState<DemoPhase>("loading");
  const [catalog, setCatalog] = useState<TopologyCatalog | null>(null);
  const [events, setEvents] = useState<DemoEvent[]>([]);
  const [prediction, setPrediction] = useState<DemoEvent | null>(null);
  const [reveal, setReveal] = useState<DemoEvent | null>(null);
  const [scanIndex, setScanIndex] = useState(-1);
  const [playing, setPlaying] = useState(false);
  const [error, setError] = useState("");
  const timers = useRef<number[]>([]);
  const playbackToken = useRef(0);
  const autoPlayed = useRef(false);

  const clearTimers = useCallback(() => {
    timers.current.forEach((timer) => window.clearTimeout(timer));
    timers.current = [];
    playbackToken.current += 1;
  }, []);

  useEffect(() => clearTimers, [clearTimers]);

  useEffect(() => {
    let cancelled = false;
    async function loadDemo() {
      try {
        const [catalogResponse, feedResponse] = await Promise.all([
          fetch(`${ASSET_ROOT}topologies.json`),
          fetch(`${ASSET_ROOT}live_feed.jsonl`),
        ]);
        if (!catalogResponse.ok || !feedResponse.ok) {
          throw new Error("Demo dosyaları bulunamadı.");
        }
        const nextCatalog = (await catalogResponse.json()) as TopologyCatalog;
        const feedText = await feedResponse.text();
        const nextEvents = feedText
          .split(/\r?\n/)
          .filter((line) => line.trim())
          .map((line) => JSON.parse(line) as unknown)
          .filter(isDemoEvent);

        if (
          nextCatalog.protocol !== "sentinel.topology" ||
          nextCatalog.schema !== 1 ||
          !nextEvents.some((event) => event.event === "prediction")
        ) {
          throw new Error("Demo verisi beklenen SENTINEL şemasında değil.");
        }
        const topologyId = nextEvents.find((event) => event.topology)?.topology;
        if (!topologyId || !nextCatalog.topologies[topologyId]) {
          throw new Error("Senaryonun topolojisi katalogda bulunamadı.");
        }
        if (!cancelled) {
          setCatalog(nextCatalog);
          setEvents(nextEvents);
          setPhase("idle");
        }
      } catch (reason) {
        if (!cancelled) {
          setError(reason instanceof Error ? reason.message : "Demo yüklenemedi.");
          setPhase("error");
        }
      }
    }
    loadDemo();
    return () => {
      cancelled = true;
    };
  }, []);

  const topologyId = useMemo(
    () => events.find((event) => event.topology)?.topology ?? "",
    [events],
  );
  const topology = catalog?.topologies[topologyId] ?? null;
  const layout = useMemo(() => (topology ? layoutTopology(topology) : null), [topology]);

  const startPlayback = useCallback(() => {
    if (!topology || !events.length) return;
    clearTimers();
    const token = playbackToken.current;
    setPrediction(null);
    setReveal(null);
    setScanIndex(-1);
    setPlaying(true);
    setPhase("idle");

    const schedule = (callback: () => void, delay: number) => {
      timers.current.push(window.setTimeout(callback, delay));
    };

    const run = (index: number) => {
      if (token !== playbackToken.current) return;
      if (index >= events.length) {
        setPlaying(false);
        return;
      }
      const event = events[index];
      if (event.event === "scan") {
        setPhase("scan");
        setScanIndex(0);
        const duration = Math.max(600, Math.min(2800, (event.duration ?? 1.2) * 1000));
        const stepMs = Math.max(18, duration / topology.n_nodes);
        let cursor = 0;
        const interval = window.setInterval(() => {
          cursor = Math.min(topology.n_nodes - 1, cursor + 1);
          setScanIndex(cursor);
        }, stepMs);
        timers.current.push(interval);
        schedule(() => {
          window.clearInterval(interval);
          setScanIndex(topology.n_nodes - 1);
          run(index + 1);
        }, duration);
        return;
      }
      if (event.event === "prediction") {
        setPrediction(event);
        setReveal(null);
        setScanIndex(-1);
        setPhase("prediction");
        schedule(() => run(index + 1), 80);
        return;
      }
      if (event.event === "wait") {
        schedule(() => run(index + 1), Math.max(0, Math.min(8000, (event.seconds ?? 0) * 1000)));
        return;
      }
      if (event.event === "reveal") {
        setReveal(event);
        setPhase("reveal");
        schedule(() => run(index + 1), 80);
        return;
      }
      setPrediction(null);
      setReveal(null);
      setScanIndex(-1);
      setPhase("idle");
      schedule(() => run(index + 1), 80);
    };

    schedule(() => run(0), 180);
  }, [clearTimers, events, topology]);

  useEffect(() => {
    if (!topology || !events.length || autoPlayed.current) return;
    if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    autoPlayed.current = true;
    const timer = window.setTimeout(startPlayback, 450);
    return () => window.clearTimeout(timer);
  }, [events.length, startPlayback, topology]);

  const reset = useCallback(() => {
    clearTimers();
    setPrediction(null);
    setReveal(null);
    setScanIndex(-1);
    setPlaying(false);
    setPhase("idle");
  }, [clearTimers]);

  const sensorMask =
    reveal?.sensor_mask ??
    prediction?.sensor_mask ??
    events.find((event) => event.event === "scan")?.sensor_mask ??
    [];
  const candidates = prediction?.top_k ?? [];
  const predictedNode = prediction?.predicted_node;
  const trueNode = reveal?.true_node;
  const candidateRank = new Map(candidates.map((candidate, index) => [candidate.node, index + 1]));
  const activePath = useMemo(() => {
    const edges = new Set<string>();
    if (predictedNode == null || !layout) return edges;
    let current: number | null | undefined = predictedNode;
    while (current != null) {
      const parent = layout.parents.get(current);
      if (parent == null) break;
      edges.add(edgeKey(current, parent));
      current = parent;
    }
    return edges;
  }, [layout, predictedNode]);

  const nodeLabel = useCallback(
    (index?: number) => {
      if (index == null || !topology) return "—";
      return topology.nodes.find((node) => node.index === index)?.label ?? String(index + 1);
    },
    [topology],
  );

  const scenarioId = events.find((event) => event.scenario_id)?.scenario_id;
  const phaseLabel = {
    loading: "Veri yükleniyor",
    error: "Yüklenemedi",
    idle: "Oynatmaya hazır",
    scan: "Şebeke taranıyor",
    prediction: "Kör tahmin gösteriliyor",
    reveal: "Gerçek etiket açıldı",
  }[phase];

  return (
    <section id="demo" className="demo-cinematic relative scroll-mt-24 overflow-hidden py-24 md:py-28">
      <div className="section-art section-art-demo pointer-events-none absolute inset-0" aria-hidden />
      <div className="bg-gridlines pointer-events-none absolute inset-0 opacity-45" aria-hidden />
      <div className="relative mx-auto max-w-7xl px-5">
        <SectionHeader
          tag="01 / Canlı Model Kanıtı"
          title="Kör tahmin. Gerçek etiket. Tek sahnede doğrulama."
          desc="Gerçek TopoFault kaydı ortak SENTINEL olay akışından tarayıcıda oynatılır. Model önce tahminini verir, doğru düğüm daha sonra açılır; MATLAB ve Raspberry Pi gerekmez."
        />

        <Reveal>
          <div className="panel demo-command-stage overflow-hidden">
            <div className="flex flex-wrap items-center justify-between gap-3 border-b border-edge px-4 py-3 md:px-5">
              <div className="flex min-w-0 items-center gap-3">
                <span
                  className={`h-2.5 w-2.5 shrink-0 rounded-full ${
                    phase === "error" ? "bg-crit" : playing ? "bg-teal status-blip" : "bg-primary"
                  }`}
                />
                <div className="min-w-0">
                  <div className="truncate text-sm font-semibold text-ink">{topology?.label ?? "SENTINEL Topoloji Akışı"}</div>
                  <div className="mt-0.5 text-[11px] text-muted" aria-live="polite">{phaseLabel}</div>
                </div>
              </div>
              <div className="flex flex-wrap items-center gap-2 text-[10.5px]">
                <span className="chip !px-2.5 !py-1">Gerçek model kaydı</span>
                <span className="chip !border-teal/30 !px-2.5 !py-1 !text-teal">Pi gerektirmez</span>
                <span className="chip !px-2.5 !py-1">Şema v1</span>
              </div>
            </div>

            {phase === "error" ? (
              <div className="p-8 text-center md:p-14">
                <div className="mx-auto flex h-12 w-12 items-center justify-center rounded-full border border-crit/40 bg-crit/10 text-xl text-crit">!</div>
                <h3 className="mt-4 text-lg font-bold">Web demosu yüklenemedi</h3>
                <p className="mx-auto mt-2 max-w-lg text-sm text-muted">{error}</p>
                <button onClick={() => window.location.reload()} className="btn-primary mt-5">Yeniden dene</button>
              </div>
            ) : (
              <div className="grid lg:grid-cols-[minmax(0,1fr)_350px]">
                <div className="relative min-h-[460px] overflow-hidden border-b border-edge bg-[#030b13] lg:min-h-[610px] lg:border-b-0 lg:border-r">
                  <div className="pointer-events-none absolute inset-0 bg-[radial-gradient(700px_420px_at_52%_42%,rgba(32,200,246,0.08),transparent_70%)]" aria-hidden />
                  {topology && layout ? (
                    <svg
                      viewBox={`0 0 ${VIEWBOX_W} ${VIEWBOX_H}`}
                      className="relative h-full min-h-[460px] w-full lg:min-h-[610px]"
                      role="img"
                      aria-label={`${topology.label} üzerinde SENTINEL arıza tahmin animasyonu`}
                    >
                      {topology.edges.map(([a, b]) => {
                        const from = layout.positions.get(a)!;
                        const to = layout.positions.get(b)!;
                        const highlighted = activePath.has(edgeKey(a, b)) && PHASE_ORDER[phase] >= PHASE_ORDER.prediction;
                        return (
                          <g key={edgeKey(a, b)}>
                            <line
                              x1={from.x}
                              y1={from.y}
                              x2={to.x}
                              y2={to.y}
                              stroke={highlighted ? "rgba(255,138,50,0.78)" : "rgba(32,200,246,0.24)"}
                              strokeWidth={highlighted ? 3 : 1.7}
                            />
                            <line
                              x1={from.x}
                              y1={from.y}
                              x2={to.x}
                              y2={to.y}
                              stroke={highlighted ? "#FFB067" : "#83E6FF"}
                              strokeWidth={highlighted ? 2 : 1.5}
                              className={highlighted ? "fault-path" : "edge-flow-slow"}
                              opacity={highlighted ? 0.9 : 0.38}
                            />
                          </g>
                        );
                      })}

                      {topology.nodes.map((node, order) => {
                        const point = layout.positions.get(node.index)!;
                        const rank = candidateRank.get(node.index);
                        const isPredicted = predictedNode === node.index && PHASE_ORDER[phase] >= PHASE_ORDER.prediction;
                        const isTruth = trueNode === node.index && phase === "reveal";
                        const isScanHead = phase === "scan" && order === scanIndex;
                        const scanned = phase === "scan" && order <= scanIndex;
                        const hasSensor = sensorMask[node.index] !== 0;
                        const fill = isPredicted
                          ? "#FF4E3D"
                          : rank
                            ? "#FF8A32"
                            : scanned
                              ? "#20C8F6"
                              : hasSensor
                                ? "rgba(25,227,208,0.22)"
                                : "rgba(32,200,246,0.09)";
                        const stroke = isPredicted
                          ? "#FFB067"
                          : rank
                            ? "#FF8A32"
                            : hasSensor
                              ? "#19E3D0"
                              : "#20C8F6";
                        return (
                          <g key={node.index}>
                            {isScanHead && (
                              <circle cx={point.x} cy={point.y} r="19" fill="none" stroke="#83E6FF" strokeWidth="2" className="fault-ring" />
                            )}
                            {isPredicted && (
                              <>
                                <circle cx={point.x} cy={point.y} r="18" fill="rgba(255,78,61,0.13)" stroke="#FF4E3D" strokeWidth="1.8" className="fault-ring" />
                                <circle cx={point.x} cy={point.y} r="18" fill="none" stroke="#FF8A32" strokeWidth="1.4" className="fault-ring delay-1" />
                              </>
                            )}
                            {rank && !isPredicted && (
                              <circle cx={point.x} cy={point.y} r="13" fill="none" stroke="#FF8A32" strokeWidth="1.5" strokeDasharray="3 3" />
                            )}
                            {isTruth && (
                              <circle cx={point.x} cy={point.y} r="16" fill="none" stroke="#4ADE9B" strokeWidth="3" className="truth-ring" />
                            )}
                            <circle
                              cx={point.x}
                              cy={point.y}
                              r={node.kind === "source" ? 9 : isPredicted ? 8.5 : 6.5}
                              fill={fill}
                              stroke={stroke}
                              strokeWidth={isPredicted ? 2.4 : 1.6}
                              style={
                                scanned || rank
                                  ? { filter: `drop-shadow(0 0 6px ${rank ? "rgba(255,138,50,0.8)" : "rgba(32,200,246,0.75)"})` }
                                  : undefined
                              }
                            />
                            {node.kind === "source" && (
                              <circle cx={point.x} cy={point.y} r="13" fill="none" stroke="#19E3D0" strokeWidth="1.5" />
                            )}
                            {rank && (
                              <text x={point.x + 12} y={point.y - 11} fill={rank === 1 ? "#FF806F" : "#FFB067"} fontSize="10" fontWeight="700">
                                TOP {rank}
                              </text>
                            )}
                            <text x={point.x} y={point.y + 22} textAnchor="middle" fill="#7F9BAB" fontSize="9.5">
                              {node.label}
                            </text>
                          </g>
                        );
                      })}
                    </svg>
                  ) : (
                    <div className="flex h-full min-h-[460px] items-center justify-center text-sm text-muted">Topoloji hazırlanıyor…</div>
                  )}

                  <div className="pointer-events-none absolute bottom-3 left-3 right-3 flex flex-wrap gap-x-4 gap-y-2 rounded-xl border border-edge bg-bg2/88 px-3 py-2 text-[10.5px] text-muted backdrop-blur-md md:right-auto">
                    <Legend color="#19E3D0" label="Sensörlü düğüm" />
                    <Legend color="#FF4E3D" label="Top-1 tahmin" />
                    <Legend color="#FF8A32" label="Top-2/3" />
                    <Legend color="#4ADE9B" label="Gerçek düğüm" ring />
                  </div>
                </div>

                <aside className="flex flex-col gap-4 bg-bg2/35 p-4 md:p-5">
                  <div>
                    <div className="label-caps mb-3">Model Sonucu</div>
                    <div className="grid grid-cols-2 gap-2.5">
                      <Metric label="Tahmin" value={nodeLabel(predictedNode)} tone={predictedNode != null ? "crit" : undefined} />
                      <Metric label="Gerçek" value={nodeLabel(trueNode)} tone={trueNode != null ? "ok" : undefined} />
                      <Metric label="Güven" value={formatPercent(prediction?.confidence)} tone={prediction ? "teal" : undefined} />
                      <Metric label="Belirsizlik" value={formatUncertainty(prediction?.uncertainty)} />
                    </div>
                    <div className="mt-2.5 rounded-xl border border-edge bg-bg2/70 p-3">
                      <div className="text-[10px] uppercase tracking-[0.16em] text-muted">Arıza türü</div>
                      <div className={`mt-1 text-sm font-semibold ${prediction ? "text-warn" : "text-muted"}`}>
                        {prediction?.fault_type_tr ?? "Tahmin bekleniyor"}
                      </div>
                    </div>
                    {phase === "reveal" && reveal && (
                      <div className={`mt-2.5 rounded-xl border p-3 ${reveal.correct ? "border-ok/35 bg-ok/10" : "border-crit/35 bg-crit/10"}`}>
                        <div className={`text-sm font-bold ${reveal.correct ? "text-ok" : "text-crit"}`}>
                          {reveal.correct ? "Tam isabet · 0 hop hata" : "Tahmin ile gerçek düğüm farklı"}
                        </div>
                        <p className="mt-1 text-[11.5px] leading-relaxed text-muted">
                          Gerçek etiket, kör tahmin gösterildikten sonra açıldı.
                        </p>
                      </div>
                    )}
                  </div>

                  <div>
                    <div className="label-caps mb-3">Top-3 Aday</div>
                    <div className="space-y-2.5">
                      {(candidates.length ? candidates : [null, null, null]).map((candidate, index) => (
                        <div key={candidate?.node ?? `empty-${index}`}>
                          <div className="mb-1 flex items-center justify-between text-[11.5px]">
                            <span className={index === 0 && candidate ? "font-semibold text-crit" : "text-muted"}>
                              {candidate ? `#${index + 1} · Düğüm ${nodeLabel(candidate.node)}` : `#${index + 1} · —`}
                            </span>
                            <span className={candidate ? "font-mono text-sky" : "text-muted"}>{formatPercent(candidate?.probability)}</span>
                          </div>
                          <div className="h-1.5 overflow-hidden rounded-full bg-bg">
                            <div
                              className={`h-full rounded-full transition-all duration-700 ${index === 0 ? "bg-crit" : "bg-warn"}`}
                              style={{ width: `${candidate ? Math.max(2, candidate.probability * 100) : 0}%` }}
                            />
                          </div>
                        </div>
                      ))}
                    </div>
                  </div>

                  <div>
                    <div className="label-caps mb-3">Doğrulama Akışı</div>
                    <ol className="space-y-2.5">
                      <TimelineStep index={1} label="Şebeke taraması" active={phase === "scan"} done={PHASE_ORDER[phase] > 1} />
                      <TimelineStep index={2} label="Kör model tahmini" active={phase === "prediction"} done={PHASE_ORDER[phase] > 2} />
                      <TimelineStep index={3} label="Gerçek etiketin açılması" active={phase === "reveal"} done={false} />
                    </ol>
                  </div>

                  <div className="mt-auto">
                    <div className="mb-3 rounded-xl border border-edge bg-bg/45 px-3 py-2.5 text-[10.5px] leading-relaxed text-muted">
                      Senaryo: <span className="font-mono text-sky">{scenarioId?.slice(-10) ?? "hazırlanıyor"}</span>
                      <span className="mx-1.5">·</span>
                      {topology?.n_nodes ?? "—"} düğüm
                    </div>
                    <div className="grid grid-cols-[1fr_auto] gap-2">
                      <button onClick={startPlayback} disabled={!topology || playing} className="btn-primary w-full disabled:cursor-wait disabled:opacity-55">
                        {playing ? "Senaryo oynatılıyor…" : prediction ? "Senaryoyu tekrar oynat" : "Gerçek kaydı oynat"}
                      </button>
                      <button onClick={reset} disabled={!prediction && phase !== "scan"} className="btn-ghost !px-3 disabled:opacity-40" aria-label="Demoyu sıfırla" title="Sıfırla">
                        ↺
                      </button>
                    </div>
                    <ReportButton />
                  </div>
                </aside>
              </div>
            )}
          </div>
        </Reveal>
      </div>
    </section>
  );
}

function Legend({ color, label, ring = false }: { color: string; label: string; ring?: boolean }) {
  return (
    <span className="flex items-center gap-1.5">
      <i className="h-2.5 w-2.5 rounded-full" style={{ background: ring ? "transparent" : color, border: `1.5px solid ${color}` }} />
      {label}
    </span>
  );
}

function Metric({ label, value, tone }: { label: string; value: string; tone?: "crit" | "ok" | "teal" }) {
  const toneClass = tone === "crit" ? "text-crit" : tone === "ok" ? "text-ok" : tone === "teal" ? "text-teal" : "text-muted";
  return (
    <div className="rounded-xl border border-edge bg-bg2/70 p-3">
      <div className="text-[9.5px] uppercase tracking-[0.14em] text-muted">{label}</div>
      <div className={`mt-1 font-['Manrope'] text-xl font-bold ${toneClass}`}>{value}</div>
    </div>
  );
}

function TimelineStep({ index, label, active, done }: { index: number; label: string; active: boolean; done: boolean }) {
  return (
    <li className="flex items-center gap-3">
      <span
        className={`flex h-7 w-7 shrink-0 items-center justify-center rounded-full border text-[11px] font-bold transition-all ${
          active
            ? "border-primary bg-primary/15 text-sky shadow-glow"
            : done
              ? "border-ok/40 bg-ok/10 text-ok"
              : "border-edge bg-bg2 text-muted"
        }`}
      >
        {done ? "✓" : index}
      </span>
      <span className={`text-[12.5px] ${active ? "font-semibold text-ink" : done ? "text-ok" : "text-muted"}`}>{label}</span>
    </li>
  );
}
