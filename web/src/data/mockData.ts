/**
 * SENTINEL tanıtım sitesi örnek verileri.
 * Bütün değerler KULLANICI ARAYÜZÜ DEMO verisidir; gerçek deney sonucu değildir.
 * Topoloji, gerçek IEEE 33-bus radyal dağıtım şebekesi yapısını izler.
 */

export interface GridNode {
  id: number;
  x: number;
  y: number;
  kind: "trafo" | "yuk" | "baglanti";
  sensor: boolean;
  /** pu gerilim (demo) */
  v: number;
  /** MW aktif güç (demo) */
  p: number;
  /** MVAr reaktif güç (demo) */
  q: number;
  /** arıza olasılığı (demo) */
  prob: number;
  /** Kirchhoff residüeli z-skoru (demo) */
  residual: number;
}

export interface GridEdge {
  from: number;
  to: number;
}

/* ---------- deterministik sözde-rastgele üretici ---------- */
export function mulberry32(seed: number) {
  let a = seed >>> 0;
  return () => {
    a |= 0;
    a = (a + 0x6d2b79f5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

/* ---------- IEEE 33-bus topolojisi ---------- */
export const FAULT_NODE = 14;
export const SENSORLESS = new Set([5, 9, 14, 17, 21, 24, 28, 31, 33]);

const MAIN_FEEDER = Array.from({ length: 18 }, (_, i) => i + 1); // 1..18
const BRANCH_A = [19, 20, 21, 22]; // 2'den ayrılır
const BRANCH_B = [23, 24, 25]; // 3'ten ayrılır
const BRANCH_C = [26, 27, 28, 29, 30, 31, 32, 33]; // 6'dan ayrılır

function feederPos(k: number) {
  return { x: 62 + (k - 1) * 52, y: 300 + 42 * Math.sin((k - 1) * 0.5) };
}

const BRANCH_A_POS = [
  { x: 152, y: 212 },
  { x: 218, y: 166 },
  { x: 288, y: 136 },
  { x: 360, y: 122 },
];
const BRANCH_B_POS = [
  { x: 202, y: 430 },
  { x: 268, y: 480 },
  { x: 338, y: 510 },
];
const BRANCH_C_POS = [
  { x: 396, y: 432 },
  { x: 462, y: 468 },
  { x: 528, y: 494 },
  { x: 594, y: 508 },
  { x: 660, y: 514 },
  { x: 726, y: 506 },
  { x: 790, y: 488 },
  { x: 854, y: 462 },
];

const rnd = mulberry32(42);

function buildNodes(): GridNode[] {
  const pos = new Map<number, { x: number; y: number }>();
  MAIN_FEEDER.forEach((id) => pos.set(id, feederPos(id)));
  BRANCH_A.forEach((id, i) => pos.set(id, BRANCH_A_POS[i]));
  BRANCH_B.forEach((id, i) => pos.set(id, BRANCH_B_POS[i]));
  BRANCH_C.forEach((id, i) => pos.set(id, BRANCH_C_POS[i]));

  return Array.from({ length: 33 }, (_, i) => {
    const id = i + 1;
    const { x, y } = pos.get(id)!;
    // ana fiderde uzaklaştıkça gerilim düşer; arıza çevresinde çöküş
    const depth =
      id <= 18 ? id - 1 : id <= 22 ? id - 17 + 1 : id <= 25 ? id - 21 + 2 : id - 20;
    let v = 1.0 - depth * 0.0042 - rnd() * 0.004;
    const distFault = Math.abs(id - FAULT_NODE);
    if (id >= 10 && id <= 18) v -= Math.max(0, 0.16 - distFault * 0.035);
    const prob =
      id === FAULT_NODE
        ? 0.927
        : Math.max(0.001, 0.05 * Math.exp(-distFault * 0.9) + rnd() * 0.004);
    const residual =
      id === FAULT_NODE
        ? 6.4
        : distFault === 1
          ? 1.9
          : 0.4 + rnd() * 0.7;
    return {
      id,
      x,
      y,
      kind: id === 1 ? "trafo" : id % 7 === 3 ? "baglanti" : "yuk",
      sensor: !SENSORLESS.has(id),
      v: Number(v.toFixed(3)),
      p: Number((0.06 + rnd() * 0.36).toFixed(2)),
      q: Number((0.02 + rnd() * 0.2).toFixed(2)),
      prob: Number(prob.toFixed(3)),
      residual: Number(residual.toFixed(2)),
    };
  });
}

export const NODES: GridNode[] = buildNodes();

export const EDGES: GridEdge[] = [
  ...MAIN_FEEDER.slice(0, -1).map((id, i) => ({ from: id, to: MAIN_FEEDER[i + 1] })),
  { from: 2, to: 19 },
  ...BRANCH_A.slice(0, -1).map((id, i) => ({ from: id, to: BRANCH_A[i + 1] })),
  { from: 3, to: 23 },
  ...BRANCH_B.slice(0, -1).map((id, i) => ({ from: id, to: BRANCH_B[i + 1] })),
  { from: 6, to: 26 },
  ...BRANCH_C.slice(0, -1).map((id, i) => ({ from: id, to: BRANCH_C[i + 1] })),
];

export const FAULT_PATH: number[] = Array.from({ length: FAULT_NODE }, (_, i) => i + 1);

/* ---------- KPI kartları ---------- */
export const KPIS = [
  { label: "İzlenen Düğüm", value: 33, suffix: "" },
  { label: "Aktif Sensör", value: 24, suffix: "" },
  { label: "Aktif Alarm", value: 1, suffix: "", tone: "warn" as const },
  { label: "Tahmin Güveni", value: 92.7, suffix: "%", decimals: 1 },
  { label: "Ortalama Tespit Süresi", value: 1.42, suffix: " sn", decimals: 2 },
  { label: "Fizik İhlal Oranı", value: 1.8, suffix: "%", decimals: 1 },
];

/* ---------- arıza sınıflandırması ---------- */
export const ACTIVE_FAULT = {
  type: "Faz-Toprak Kısa Devresi",
  node: FAULT_NODE,
  phase: "A-G",
  start: "10:42:17.234",
  resistance: "8,4 Ω",
  severity: "Yüksek",
  confidence: 92.7,
  note: "Düğüm 14 sensörsüzdür; konum, komşu ölçümlerinin yayılan etkisinden bulunmuştur.",
};

export const CLASS_PROBS = [
  { name: "Kısa Devre", p: 92.7, tone: "crit" },
  { name: "Hat Kopması", p: 2.9, tone: "muted" },
  { name: "Aşırı Yük", p: 1.9, tone: "muted" },
  { name: "Faz Dengesizliği", p: 1.6, tone: "muted" },
  { name: "Sağlıklı", p: 0.9, tone: "ok" },
] as const;

/* ---------- zaman serileri ---------- */
export interface TimePoint {
  t: number; // saniye
  faultNode: number;
  healthyNode: number;
}

export const FAULT_ONSET_S = 1.2;
const T_STEPS = 24;

function series(
  base: number,
  noise: number,
  faultDelta: number,
  shape: "step" | "ramp" | "spike",
  seed: number,
): TimePoint[] {
  const r = mulberry32(seed);
  return Array.from({ length: T_STEPS }, (_, i) => {
    const t = Number((i * 0.1).toFixed(1));
    const active = t >= FAULT_ONSET_S;
    const k = shape === "ramp" ? Math.min(1, (t - FAULT_ONSET_S) / 0.6) : 1;
    const spike =
      shape === "spike" && active
        ? Math.exp(-((t - FAULT_ONSET_S) * 3.2)) * 0.55 + 0.45
        : 1;
    return {
      t,
      faultNode: Number(
        (base + (r() - 0.5) * noise + (active ? faultDelta * k * spike : 0)).toFixed(3),
      ),
      healthyNode: Number((base + (r() - 0.5) * noise * 0.8).toFixed(3)),
    };
  });
}

export const TIME_SERIES: Record<string, { label: string; unit: string; data: TimePoint[] }> = {
  voltage: { label: "Gerilim", unit: "pu", data: series(0.98, 0.008, -0.27, "step", 7) },
  current: { label: "Akım", unit: "A", data: series(96, 6, 214, "spike", 11) },
  activeP: { label: "Aktif Güç", unit: "MW", data: series(0.24, 0.02, 0.58, "ramp", 13) },
  reactiveQ: { label: "Reaktif Güç", unit: "MVAr", data: series(0.11, 0.012, 0.34, "ramp", 17) },
  residual: { label: "Kirchhoff Residüeli", unit: "z", data: series(0.8, 0.35, 5.6, "step", 19) },
};

/* ---------- sensör durumu ---------- */
export const SENSORS = [
  { id: "VS-101", name: "Gerilim Sensörü", node: 4, status: "Çevrimiçi" },
  { id: "CS-102", name: "Akım Sensörü", node: 11, status: "Çevrimiçi" },
  { id: "PM-201", name: "Güç Ölçer", node: 19, status: "Gecikmeli" },
  { id: "IO-301", name: "I/O Modülü", node: 30, status: "Veri Yok" },
] as const;

/* ---------- son olaylar ---------- */
export interface FaultEvent {
  time: string;
  type: string;
  predicted: number;
  actual: number | "-";
  confidence: number;
  hopError: number | "-";
  status: "Aktif" | "İncelendi" | "Kapatıldı";
  synthetic?: boolean;
}

export const EVENTS: FaultEvent[] = [
  { time: "10:42:17.234", type: "Faz-Toprak Kısa Devresi", predicted: 14, actual: 14, confidence: 92.7, hopError: 0, status: "Aktif" },
  { time: "09:15:44.102", type: "Faz-Faz Kısa Devresi", predicted: 27, actual: 28, confidence: 89.1, hopError: 1, status: "İncelendi" },
  { time: "07:03:21.889", type: "Aşırı Yük", predicted: 30, actual: 30, confidence: 84.6, hopError: 0, status: "İncelendi" },
  { time: "05:48:02.410", type: "Faz Dengesizliği", predicted: 21, actual: 20, confidence: 71.3, hopError: 1, status: "Kapatıldı" },
  { time: "02:19:56.007", type: "Hat Kopması", predicted: 17, actual: 17, confidence: 95.2, hopError: 0, status: "Kapatıldı" },
];

/* ---------- FaultVerse ---------- */
export const VAE_CONDITIONS = [
  "Arıza türü",
  "Arıza düğümü",
  "Yük seviyesi",
  "Arıza şiddeti",
  "Gürültü seviyesi",
  "Sensör görünürlüğü",
];

export const QUALITY_SCORES = [
  { key: "stat", name: "İstatistiksel Benzerlik", value: 0.87, desc: "Kanal bazında ortalama ve varyans uyumu" },
  { key: "spec", name: "Spektral Uyum", value: 0.91, desc: "FFT genlik spektrumu kosinüs benzerliği" },
  { key: "phys", name: "Fiziksel Tutarlılık", value: 0.94, desc: "Güç akışı denklemleri ve sınır kontrolü" },
  { key: "div", name: "Çeşitlilik", value: 0.82, desc: "Gerçek dağılımın kapsanma oranı" },
  { key: "down", name: "Aşağı-Akış Fayda Skoru", value: 0.78, desc: "TSTR: sentetikle eğit, gerçekle doğrula" },
];

export interface SynthRecord {
  id: string;
  cls: string;
  node: number;
  severity: number;
  coverage: number;
  quality: number;
  status: "Kabul" | "Red";
}

export const SYNTH_SEED: SynthRecord[] = [
  { id: "SYN-0412", cls: "Faz Dengesizliği", node: 9, severity: 0.62, coverage: 0.5, quality: 0.81, status: "Kabul" },
  { id: "SYN-0411", cls: "Faz Dengesizliği", node: 26, severity: 1.14, coverage: 0.7, quality: 0.77, status: "Kabul" },
  { id: "SYN-0410", cls: "Kısa Devre", node: 15, severity: 1.86, coverage: 0.3, quality: 0.84, status: "Kabul" },
  { id: "SYN-0409", cls: "Hat Kopması", node: 22, severity: 0.94, coverage: 1.0, quality: 0.52, status: "Red" },
];

export const SYNTH_CLASSES = ["Faz Dengesizliği", "Kısa Devre", "Hat Kopması", "Aşırı Yük"];

/* ---------- deneyler ---------- */
export const MODELS = ["Baseline GNN", "GRU + GATv2", "GRU + GATv2 + Fizik", "Tam SENTINEL"];

export const EXPERIMENT_BARS = [
  { metric: "Macro F1", "Baseline GNN": 0.62, "GRU + GATv2": 0.68, "GRU + GATv2 + Fizik": 0.79, "Tam SENTINEL": 0.84 },
  { metric: "Nadir Sınıf F1", "Baseline GNN": 0.31, "GRU + GATv2": 0.38, "GRU + GATv2 + Fizik": 0.52, "Tam SENTINEL": 0.69 },
  { metric: "Düğüm Doğruluğu", "Baseline GNN": 0.55, "GRU + GATv2": 0.61, "GRU + GATv2 + Fizik": 0.72, "Tam SENTINEL": 0.81 },
];

export const EXPERIMENT_LINES = [
  { model: "Baseline GNN", hop: 1.9, violation: 9.4, ece: 0.11 },
  { model: "GRU + GATv2", hop: 1.6, violation: 7.2, ece: 0.09 },
  { model: "GRU + GATv2 + Fizik", hop: 1.1, violation: 3.1, ece: 0.06 },
  { model: "Tam SENTINEL", hop: 0.8, violation: 1.8, ece: 0.04 },
];

export const HYPOTHESES = [
  { id: "H1", text: "Sentetik veri artırımı nadir sınıf F1 skorunu artırır.", status: "Test Ediliyor" },
  { id: "H2", text: "Fizik-bilgili kayıp görülmemiş topolojide başarıyı artırır.", status: "Test Ediliyor" },
  { id: "H3", text: "Sentetik veri ile daha az etiket kullanılarak benzer başarı elde edilir.", status: "Test Ediliyor" },
  { id: "H4", text: "Fizik-bilgili kayıp fiziksel olarak imkânsız tahminleri azaltır.", status: "Test Ediliyor" },
] as const;

/* ---------- ekip ---------- */
export const TEAM = [
  { name: "Ayşenisa Yaşar", role: "Makine Öğrenmesi ve Entegrasyon", icon: "ml" },
  { name: "Beyza Sağ", role: "Veri Tabanı ve Veri Yönetimi", icon: "db" },
  { name: "Yunus Emre Yazıcıoğlu", role: "Frontend ve Görselleştirme", icon: "ui" },
  { name: "Barış Taşkeser", role: "Fiziksel LED Demo ve Donanım", icon: "hw" },
] as const;

export const TECH_TAGS = [
  "pandapower",
  "PyTorch Geometric",
  "GATv2",
  "Conditional VAE",
  "Physics-Informed AI",
];
