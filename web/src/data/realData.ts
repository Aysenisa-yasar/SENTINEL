/**
 * SENTINEL tanıtım sitesi verisi — OTOMATİK ÜRETİLDİ, ELLE DÜZENLEMEYİN.
 *
 * Kaynak: scripts/export_web_data.py
 *   outputs/report.json · outputs/faultverse_data_card.json · site/site_data.js
 *
 * Bütün değerler GERÇEK koşu sonuçlarıdır: topoloji IEEE 33-bus'ın kendisi,
 * zaman serileri pandapower üç fazlı güç akışından, tahminler eğitilmiş
 * TopoFault modelinden gelir. Üretim tarihi: 2026-08-06
 */

export interface GridNode {
  id: number;
  x: number;
  y: number;
  kind: "trafo" | "yuk" | "baglanti";
  sensor: boolean;
  /** pu gerilim (gerçek, t=23) */
  v: number;
  /** MW aktif güç */
  p: number;
  /** MVAr reaktif güç */
  q: number;
  /** modelin arıza olasılığı */
  prob: number;
  /** Kirchhoff residüeli z-skoru */
  residual: number;
}

export interface GridEdge {
  from: number;
  to: number;
}

export function mulberry32(seed: number) {
  return function () {
    seed |= 0;
    seed = (seed + 0x6d2b79f5) | 0;
    let t = Math.imul(seed ^ (seed >>> 15), 1 | seed);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

/** Gerçek arıza düğümü (simülasyon etiketi) */
export const FAULT_NODE = 21;
/** Modelin bulduğu düğüm */
export const PREDICTED_NODE = 21;
/** Sensörsüz düğümler (gerçek maske) */
export const SENSORLESS = new Set([]);

export const NODES: GridNode[] = [
  {
    "id": 0,
    "x": 100.0,
    "y": 14.16,
    "kind": "trafo",
    "sensor": true,
    "v": 1.0001,
    "p": 0.094,
    "q": 0.037,
    "prob": 0.0007,
    "residual": 0.935
  },
  {
    "id": 1,
    "x": 88.78,
    "y": 22.18,
    "kind": "baglanti",
    "sensor": true,
    "v": 0.9971,
    "p": 0.101,
    "q": 0.04,
    "prob": 0.0008,
    "residual": 1.008
  },
  {
    "id": 2,
    "x": 94.37,
    "y": 37.46,
    "kind": "baglanti",
    "sensor": true,
    "v": 0.9843,
    "p": 0.103,
    "q": 0.041,
    "prob": 0.0009,
    "residual": 1.032
  },
  {
    "id": 3,
    "x": 83.65,
    "y": 39.94,
    "kind": "yuk",
    "sensor": true,
    "v": 0.977,
    "p": 0.104,
    "q": 0.042,
    "prob": 0.0007,
    "residual": -1.041
  },
  {
    "id": 4,
    "x": 70.51,
    "y": 40.7,
    "kind": "yuk",
    "sensor": true,
    "v": 0.97,
    "p": 0.06,
    "q": 0.024,
    "prob": 0.0007,
    "residual": -0.599
  },
  {
    "id": 5,
    "x": 56.87,
    "y": 44.1,
    "kind": "baglanti",
    "sensor": true,
    "v": 0.9528,
    "p": 0.015,
    "q": 0.006,
    "prob": 0.0006,
    "residual": -0.152
  },
  {
    "id": 6,
    "x": 46.16,
    "y": 35.07,
    "kind": "yuk",
    "sensor": true,
    "v": 0.9492,
    "p": 0.188,
    "q": 0.075,
    "prob": 0.0004,
    "residual": 1.881
  },
  {
    "id": 7,
    "x": 37.9,
    "y": 24.38,
    "kind": "baglanti",
    "sensor": true,
    "v": 0.9457,
    "p": 0.297,
    "q": 0.119,
    "prob": 0.0022,
    "residual": 2.972
  },
  {
    "id": 8,
    "x": 22.65,
    "y": 27.02,
    "kind": "baglanti",
    "sensor": true,
    "v": 0.9393,
    "p": 0.076,
    "q": 0.03,
    "prob": 0.0003,
    "residual": -0.756
  },
  {
    "id": 9,
    "x": 16.29,
    "y": 14.67,
    "kind": "yuk",
    "sensor": true,
    "v": 0.9332,
    "p": 0.056,
    "q": 0.022,
    "prob": 0.0009,
    "residual": 0.559
  },
  {
    "id": 10,
    "x": 12.36,
    "y": 0.0,
    "kind": "yuk",
    "sensor": true,
    "v": 0.9329,
    "p": 0.007,
    "q": 0.003,
    "prob": 0.0012,
    "residual": 0.07
  },
  {
    "id": 11,
    "x": 21.54,
    "y": 0.03,
    "kind": "baglanti",
    "sensor": true,
    "v": 0.9313,
    "p": 0.076,
    "q": 0.03,
    "prob": 0.0004,
    "residual": -0.758
  },
  {
    "id": 12,
    "x": 4.98,
    "y": 8.32,
    "kind": "yuk",
    "sensor": true,
    "v": 0.9255,
    "p": 0.146,
    "q": 0.059,
    "prob": 0.0008,
    "residual": -1.464
  },
  {
    "id": 13,
    "x": 0.0,
    "y": 22.59,
    "kind": "yuk",
    "sensor": true,
    "v": 0.9233,
    "p": 0.074,
    "q": 0.029,
    "prob": 0.0004,
    "residual": -0.735
  },
  {
    "id": 14,
    "x": 9.18,
    "y": 34.06,
    "kind": "baglanti",
    "sensor": true,
    "v": 0.9224,
    "p": 0.041,
    "q": 0.016,
    "prob": 0.0005,
    "residual": 0.412
  },
  {
    "id": 15,
    "x": 2.98,
    "y": 47.28,
    "kind": "yuk",
    "sensor": true,
    "v": 0.9205,
    "p": 0.022,
    "q": 0.009,
    "prob": 0.0004,
    "residual": 0.225
  },
  {
    "id": 16,
    "x": 1.46,
    "y": 61.63,
    "kind": "yuk",
    "sensor": true,
    "v": 0.9188,
    "p": 0.07,
    "q": 0.028,
    "prob": 0.0004,
    "residual": -0.698
  },
  {
    "id": 17,
    "x": 5.44,
    "y": 75.8,
    "kind": "yuk",
    "sensor": true,
    "v": 0.9188,
    "p": 0.004,
    "q": 0.001,
    "prob": 0.0005,
    "residual": 0.035
  },
  {
    "id": 18,
    "x": 75.94,
    "y": 12.46,
    "kind": "yuk",
    "sensor": true,
    "v": 0.9967,
    "p": 0.083,
    "q": 0.033,
    "prob": 0.0003,
    "residual": 0.828
  },
  {
    "id": 19,
    "x": 61.04,
    "y": 8.47,
    "kind": "yuk",
    "sensor": true,
    "v": 0.9947,
    "p": 0.063,
    "q": 0.025,
    "prob": 0.0029,
    "residual": -0.632
  },
  {
    "id": 20,
    "x": 45.95,
    "y": 11.4,
    "kind": "baglanti",
    "sensor": true,
    "v": 0.9941,
    "p": 0.8,
    "q": 0.32,
    "prob": 0.1758,
    "residual": 8.0
  },
  {
    "id": 21,
    "x": 36.39,
    "y": 0.47,
    "kind": "yuk",
    "sensor": true,
    "v": 0.0002,
    "p": 0.106,
    "q": 0.042,
    "prob": 0.7993,
    "residual": 1.056
  },
  {
    "id": 22,
    "x": 97.96,
    "y": 53.04,
    "kind": "yuk",
    "sensor": true,
    "v": 0.98,
    "p": 0.211,
    "q": 0.085,
    "prob": 0.0007,
    "residual": 2.113
  },
  {
    "id": 23,
    "x": 95.18,
    "y": 68.47,
    "kind": "yuk",
    "sensor": true,
    "v": 0.9741,
    "p": 0.034,
    "q": 0.014,
    "prob": 0.0006,
    "residual": -0.339
  },
  {
    "id": 24,
    "x": 86.61,
    "y": 81.77,
    "kind": "yuk",
    "sensor": true,
    "v": 0.9708,
    "p": 0.131,
    "q": 0.052,
    "prob": 0.0004,
    "residual": -1.309
  },
  {
    "id": 25,
    "x": 56.51,
    "y": 57.67,
    "kind": "yuk",
    "sensor": true,
    "v": 0.9504,
    "p": 0.036,
    "q": 0.014,
    "prob": 0.0005,
    "residual": 0.357
  },
  {
    "id": 26,
    "x": 59.82,
    "y": 70.2,
    "kind": "yuk",
    "sensor": true,
    "v": 0.9484,
    "p": 0.014,
    "q": 0.006,
    "prob": 0.0005,
    "residual": 0.138
  },
  {
    "id": 27,
    "x": 66.09,
    "y": 81.06,
    "kind": "yuk",
    "sensor": true,
    "v": 0.9383,
    "p": 0.293,
    "q": 0.117,
    "prob": 0.0008,
    "residual": 2.934
  },
  {
    "id": 28,
    "x": 72.67,
    "y": 90.04,
    "kind": "baglanti",
    "sensor": true,
    "v": 0.9297,
    "p": 0.009,
    "q": 0.003,
    "prob": 0.0005,
    "residual": 0.086
  },
  {
    "id": 29,
    "x": 58.56,
    "y": 98.16,
    "kind": "yuk",
    "sensor": true,
    "v": 0.9264,
    "p": 0.056,
    "q": 0.022,
    "prob": 0.0009,
    "residual": 0.556
  },
  {
    "id": 30,
    "x": 42.68,
    "y": 100.0,
    "kind": "yuk",
    "sensor": true,
    "v": 0.9227,
    "p": 0.148,
    "q": 0.059,
    "prob": 0.0013,
    "residual": 1.477
  },
  {
    "id": 31,
    "x": 27.37,
    "y": 96.31,
    "kind": "yuk",
    "sensor": true,
    "v": 0.921,
    "p": 0.198,
    "q": 0.079,
    "prob": 0.0018,
    "residual": 1.982
  },
  {
    "id": 32,
    "x": 14.41,
    "y": 87.91,
    "kind": "yuk",
    "sensor": true,
    "v": 0.9215,
    "p": 0.141,
    "q": 0.056,
    "prob": 0.0008,
    "residual": 1.407
  }
];

export const EDGES: GridEdge[] = [
  {
    "from": 0,
    "to": 1
  },
  {
    "from": 1,
    "to": 2
  },
  {
    "from": 2,
    "to": 3
  },
  {
    "from": 3,
    "to": 4
  },
  {
    "from": 4,
    "to": 5
  },
  {
    "from": 5,
    "to": 6
  },
  {
    "from": 6,
    "to": 7
  },
  {
    "from": 7,
    "to": 8
  },
  {
    "from": 8,
    "to": 9
  },
  {
    "from": 9,
    "to": 10
  },
  {
    "from": 10,
    "to": 11
  },
  {
    "from": 11,
    "to": 12
  },
  {
    "from": 12,
    "to": 13
  },
  {
    "from": 13,
    "to": 14
  },
  {
    "from": 14,
    "to": 15
  },
  {
    "from": 15,
    "to": 16
  },
  {
    "from": 16,
    "to": 17
  },
  {
    "from": 1,
    "to": 18
  },
  {
    "from": 18,
    "to": 19
  },
  {
    "from": 19,
    "to": 20
  },
  {
    "from": 20,
    "to": 21
  },
  {
    "from": 2,
    "to": 22
  },
  {
    "from": 22,
    "to": 23
  },
  {
    "from": 23,
    "to": 24
  },
  {
    "from": 5,
    "to": 25
  },
  {
    "from": 25,
    "to": 26
  },
  {
    "from": 26,
    "to": 27
  },
  {
    "from": 27,
    "to": 28
  },
  {
    "from": 28,
    "to": 29
  },
  {
    "from": 29,
    "to": 30
  },
  {
    "from": 30,
    "to": 31
  },
  {
    "from": 31,
    "to": 32
  },
  {
    "from": 7,
    "to": 20
  },
  {
    "from": 8,
    "to": 14
  },
  {
    "from": 11,
    "to": 21
  },
  {
    "from": 17,
    "to": 32
  },
  {
    "from": 24,
    "to": 28
  }
];

/** Kaynaktan trafo merkezine giden yol (etki yayılımı) */
export const FAULT_PATH: number[] = [
  11,
  20,
  21
];

/* ---------- KPI kartları (gerçek rapor) ---------- */
export interface Kpi {
  label: string;
  value: number;
  suffix: string;
  tone?: "warn";
  decimals?: number;
}

export const KPIS: Kpi[] = [
  {
    "label": "İzlenen Düğüm",
    "value": 33,
    "suffix": ""
  },
  {
    "label": "Aktif Sensör",
    "value": 33,
    "suffix": ""
  },
  {
    "label": "Aktif Alarm",
    "value": 1,
    "suffix": "",
    "tone": "warn"
  },
  {
    "label": "Tahmin Güveni",
    "value": 79.9,
    "suffix": "%",
    "decimals": 1
  },
  {
    "label": "Görülmemiş Şebekede İsabet",
    "value": 79.2,
    "suffix": "%",
    "decimals": 1
  },
  {
    "label": "Fizik İhlal Oranı",
    "value": 22.4,
    "suffix": "%",
    "decimals": 1
  }
];

/* ---------- aktif arıza (gerçek model çıktısı) ---------- */
export const ACTIVE_FAULT = {
  "type": "Hat kopması",
  "node": 21,
  "predicted": 21,
  "phase": "3F ölçüm",
  "start": "2026-08-06 · t=23",
  "resistance": "şiddet 1.18",
  "severity": "Yüksek",
  "confidence": 79.9,
  "note": "Düğüm 21 ölçülüdür; konum komşu ölçümlerinin yayılan etkisinden ve Kirchhoff residüelinden bulunmuştur."
};

export const CLASS_PROBS = [
  {
    "name": "Hat kopması",
    "p": 96.8,
    "tone": "crit"
  },
  {
    "name": "Sağlıklı",
    "p": 0.8,
    "tone": "ok"
  },
  {
    "name": "Kısa devre",
    "p": 0.8,
    "tone": "muted"
  },
  {
    "name": "Aşırı yük",
    "p": 0.8,
    "tone": "muted"
  },
  {
    "name": "Faz dengesizliği",
    "p": 0.8,
    "tone": "muted"
  }
] as const;

/* ---------- zaman serileri (gerçek 3F güç akışı) ---------- */
export interface TimePoint {
  t: number;
  faultNode: number;
  healthyNode: number;
}

export const FAULT_ONSET_S = 1.2;

export const TIME_SERIES: Record<string, { label: string; unit: string; data: TimePoint[] }> = {
  "voltage": {
    "label": "Gerilim",
    "unit": "pu",
    "data": [
      {
        "t": 0.0,
        "faultNode": 0.9917,
        "healthyNode": 1.0006
      },
      {
        "t": 0.1,
        "faultNode": 0.9916,
        "healthyNode": 0.9995
      },
      {
        "t": 0.2,
        "faultNode": 0.992,
        "healthyNode": 0.9999
      },
      {
        "t": 0.3,
        "faultNode": 0.9908,
        "healthyNode": 1.0001
      },
      {
        "t": 0.4,
        "faultNode": 0.9911,
        "healthyNode": 1.0002
      },
      {
        "t": 0.5,
        "faultNode": 0.9914,
        "healthyNode": 0.9998
      },
      {
        "t": 0.6,
        "faultNode": 0.9918,
        "healthyNode": 1.0003
      },
      {
        "t": 0.7,
        "faultNode": 0.9925,
        "healthyNode": 1.0001
      },
      {
        "t": 0.8,
        "faultNode": 0.9929,
        "healthyNode": 1.0002
      },
      {
        "t": 0.9,
        "faultNode": 0.9924,
        "healthyNode": 1.0
      },
      {
        "t": 1.0,
        "faultNode": 0.9931,
        "healthyNode": 1.0
      },
      {
        "t": 1.1,
        "faultNode": 0.9935,
        "healthyNode": 0.9997
      },
      {
        "t": 1.2,
        "faultNode": 0.9938,
        "healthyNode": 1.0
      },
      {
        "t": 1.3,
        "faultNode": 0.9947,
        "healthyNode": 0.9994
      },
      {
        "t": 1.4,
        "faultNode": 0.0001,
        "healthyNode": 1.0004
      },
      {
        "t": 1.5,
        "faultNode": 0.0002,
        "healthyNode": 0.9993
      },
      {
        "t": 1.6,
        "faultNode": 0.0002,
        "healthyNode": 0.9994
      },
      {
        "t": 1.7,
        "faultNode": 0.0003,
        "healthyNode": 0.9999
      },
      {
        "t": 1.8,
        "faultNode": 0.0002,
        "healthyNode": 1.0005
      },
      {
        "t": 1.9,
        "faultNode": 0.0002,
        "healthyNode": 0.9993
      },
      {
        "t": 2.0,
        "faultNode": 0.0007,
        "healthyNode": 0.9995
      },
      {
        "t": 2.1,
        "faultNode": 0.0001,
        "healthyNode": 0.9999
      },
      {
        "t": 2.2,
        "faultNode": 0.0004,
        "healthyNode": 0.9999
      },
      {
        "t": 2.3,
        "faultNode": 0.0002,
        "healthyNode": 1.0001
      }
    ]
  },
  "negSeq": {
    "label": "Negatif Bileşen V2",
    "unit": "%",
    "data": [
      {
        "t": 0.0,
        "faultNode": 0.012,
        "healthyNode": 0.049
      },
      {
        "t": 0.1,
        "faultNode": 0.045,
        "healthyNode": 0.032
      },
      {
        "t": 0.2,
        "faultNode": 0.014,
        "healthyNode": 0.016
      },
      {
        "t": 0.3,
        "faultNode": 0.05,
        "healthyNode": 0.04
      },
      {
        "t": 0.4,
        "faultNode": 0.018,
        "healthyNode": 0.02
      },
      {
        "t": 0.5,
        "faultNode": 0.055,
        "healthyNode": 0.021
      },
      {
        "t": 0.6,
        "faultNode": 0.03,
        "healthyNode": 0.034
      },
      {
        "t": 0.7,
        "faultNode": 0.062,
        "healthyNode": 0.025
      },
      {
        "t": 0.8,
        "faultNode": 0.033,
        "healthyNode": 0.024
      },
      {
        "t": 0.9,
        "faultNode": 0.075,
        "healthyNode": 0.038
      },
      {
        "t": 1.0,
        "faultNode": 0.043,
        "healthyNode": 0.035
      },
      {
        "t": 1.1,
        "faultNode": 0.007,
        "healthyNode": 0.004
      },
      {
        "t": 1.2,
        "faultNode": 0.016,
        "healthyNode": 0.007
      },
      {
        "t": 1.3,
        "faultNode": 0.03,
        "healthyNode": 0.072
      },
      {
        "t": 1.4,
        "faultNode": 0.0,
        "healthyNode": 0.061
      },
      {
        "t": 1.5,
        "faultNode": 0.0,
        "healthyNode": 0.024
      },
      {
        "t": 1.6,
        "faultNode": 0.0,
        "healthyNode": 0.023
      },
      {
        "t": 1.7,
        "faultNode": 0.0,
        "healthyNode": 0.005
      },
      {
        "t": 1.8,
        "faultNode": 0.0,
        "healthyNode": 0.033
      },
      {
        "t": 1.9,
        "faultNode": 0.0,
        "healthyNode": 0.049
      },
      {
        "t": 2.0,
        "faultNode": 0.0,
        "healthyNode": 0.003
      },
      {
        "t": 2.1,
        "faultNode": 0.0,
        "healthyNode": 0.042
      },
      {
        "t": 2.2,
        "faultNode": 0.0,
        "healthyNode": 0.028
      },
      {
        "t": 2.3,
        "faultNode": 0.0,
        "healthyNode": 0.039
      }
    ]
  },
  "zeroSeq": {
    "label": "Sıfır Bileşen V0",
    "unit": "%",
    "data": [
      {
        "t": 0.0,
        "faultNode": 0.037,
        "healthyNode": 0.053
      },
      {
        "t": 0.1,
        "faultNode": 0.054,
        "healthyNode": 0.023
      },
      {
        "t": 0.2,
        "faultNode": 0.007,
        "healthyNode": 0.042
      },
      {
        "t": 0.3,
        "faultNode": 0.035,
        "healthyNode": 0.057
      },
      {
        "t": 0.4,
        "faultNode": 0.025,
        "healthyNode": 0.067
      },
      {
        "t": 0.5,
        "faultNode": 0.035,
        "healthyNode": 0.035
      },
      {
        "t": 0.6,
        "faultNode": 0.026,
        "healthyNode": 0.098
      },
      {
        "t": 0.7,
        "faultNode": 0.028,
        "healthyNode": 0.024
      },
      {
        "t": 0.8,
        "faultNode": 0.034,
        "healthyNode": 0.076
      },
      {
        "t": 0.9,
        "faultNode": 0.032,
        "healthyNode": 0.032
      },
      {
        "t": 1.0,
        "faultNode": 0.073,
        "healthyNode": 0.02
      },
      {
        "t": 1.1,
        "faultNode": 0.019,
        "healthyNode": 0.027
      },
      {
        "t": 1.2,
        "faultNode": 0.034,
        "healthyNode": 0.03
      },
      {
        "t": 1.3,
        "faultNode": 0.018,
        "healthyNode": 0.001
      },
      {
        "t": 1.4,
        "faultNode": 0.0,
        "healthyNode": 0.035
      },
      {
        "t": 1.5,
        "faultNode": 0.0,
        "healthyNode": 0.036
      },
      {
        "t": 1.6,
        "faultNode": 0.0,
        "healthyNode": 0.013
      },
      {
        "t": 1.7,
        "faultNode": 0.0,
        "healthyNode": 0.032
      },
      {
        "t": 1.8,
        "faultNode": 0.0,
        "healthyNode": 0.024
      },
      {
        "t": 1.9,
        "faultNode": 0.0,
        "healthyNode": 0.036
      },
      {
        "t": 2.0,
        "faultNode": 0.0,
        "healthyNode": 0.026
      },
      {
        "t": 2.1,
        "faultNode": 0.0,
        "healthyNode": 0.018
      },
      {
        "t": 2.2,
        "faultNode": 0.0,
        "healthyNode": 0.029
      },
      {
        "t": 2.3,
        "faultNode": 0.0,
        "healthyNode": 0.033
      }
    ]
  },
  "residual": {
    "label": "Kirchhoff Residüeli",
    "unit": "z",
    "data": [
      {
        "t": 0.0,
        "faultNode": 1.11,
        "healthyNode": -0.085
      },
      {
        "t": 0.1,
        "faultNode": -0.095,
        "healthyNode": -0.269
      },
      {
        "t": 0.2,
        "faultNode": 2.622,
        "healthyNode": 0.596
      },
      {
        "t": 0.3,
        "faultNode": 0.294,
        "healthyNode": -1.761
      },
      {
        "t": 0.4,
        "faultNode": -0.382,
        "healthyNode": -1.184
      },
      {
        "t": 0.5,
        "faultNode": -1.194,
        "healthyNode": -0.271
      },
      {
        "t": 0.6,
        "faultNode": -0.663,
        "healthyNode": 1.237
      },
      {
        "t": 0.7,
        "faultNode": -0.356,
        "healthyNode": -0.664
      },
      {
        "t": 0.8,
        "faultNode": 2.107,
        "healthyNode": -0.33
      },
      {
        "t": 0.9,
        "faultNode": -0.76,
        "healthyNode": -0.34
      },
      {
        "t": 1.0,
        "faultNode": -0.241,
        "healthyNode": -0.997
      },
      {
        "t": 1.1,
        "faultNode": -0.937,
        "healthyNode": -0.822
      },
      {
        "t": 1.2,
        "faultNode": -1.712,
        "healthyNode": -0.414
      },
      {
        "t": 1.3,
        "faultNode": 2.367,
        "healthyNode": 1.323
      },
      {
        "t": 1.4,
        "faultNode": -1.729,
        "healthyNode": 0.6
      },
      {
        "t": 1.5,
        "faultNode": -0.275,
        "healthyNode": 2.009
      },
      {
        "t": 1.6,
        "faultNode": -1.28,
        "healthyNode": 0.903
      },
      {
        "t": 1.7,
        "faultNode": -0.917,
        "healthyNode": -0.778
      },
      {
        "t": 1.8,
        "faultNode": -1.38,
        "healthyNode": -0.941
      },
      {
        "t": 1.9,
        "faultNode": -1.406,
        "healthyNode": 0.645
      },
      {
        "t": 2.0,
        "faultNode": 1.457,
        "healthyNode": 1.473
      },
      {
        "t": 2.1,
        "faultNode": -1.628,
        "healthyNode": -0.049
      },
      {
        "t": 2.2,
        "faultNode": -0.312,
        "healthyNode": -0.369
      },
      {
        "t": 2.3,
        "faultNode": 1.056,
        "healthyNode": 0.935
      }
    ]
  }
};

/* ---------- sensörler (gerçek maskeden) ---------- */
export const SENSORS = [
  {
    "id": "PMU-100",
    "name": "3F Gerilim/Güç Ölçer",
    "node": 0,
    "status": "Çevrimiçi"
  },
  {
    "id": "PMU-101",
    "name": "3F Gerilim/Güç Ölçer",
    "node": 1,
    "status": "Çevrimiçi"
  },
  {
    "id": "PMU-102",
    "name": "3F Gerilim/Güç Ölçer",
    "node": 2,
    "status": "Çevrimiçi"
  },
  {
    "id": "PMU-103",
    "name": "3F Gerilim/Güç Ölçer",
    "node": 3,
    "status": "Çevrimiçi"
  }
] as const;

/* ---------- olaylar: her satır gerçek bir senaryo tahmini ---------- */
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
  {
    "time": "CIGRE MV · şiddet 1.80",
    "type": "Kısa devre",
    "predicted": 6,
    "actual": 6,
    "confidence": 94.6,
    "hopError": 0,
    "status": "İncelendi"
  },
  {
    "time": "CIGRE MV · şiddet 1.86",
    "type": "Aşırı yük",
    "predicted": 1,
    "actual": 1,
    "confidence": 89.9,
    "hopError": 0,
    "status": "İncelendi"
  },
  {
    "time": "CIGRE MV · şiddet 1.28",
    "type": "Hat kopması",
    "predicted": 5,
    "actual": 5,
    "confidence": 86.5,
    "hopError": 0,
    "status": "İncelendi"
  },
  {
    "time": "IEEE 33 · şiddet 1.18",
    "type": "Hat kopması",
    "predicted": 21,
    "actual": 21,
    "confidence": 79.9,
    "hopError": 0,
    "status": "Aktif"
  },
  {
    "time": "IEEE 33 · şiddet 1.41",
    "type": "Aşırı yük",
    "predicted": 32,
    "actual": 32,
    "confidence": 69.3,
    "hopError": 0,
    "status": "İncelendi"
  },
  {
    "time": "IEEE 33 · şiddet 1.19",
    "type": "Faz dengesizliği",
    "predicted": 30,
    "actual": 30,
    "confidence": 54.4,
    "hopError": 0,
    "status": "İncelendi"
  },
  {
    "time": "IEEE 33 · şiddet 1.01",
    "type": "Kısa devre",
    "predicted": 31,
    "actual": 31,
    "confidence": 42.6,
    "hopError": 0,
    "status": "İncelendi"
  },
  {
    "time": "CIGRE MV · şiddet 0.99",
    "type": "Faz dengesizliği",
    "predicted": 11,
    "actual": 11,
    "confidence": 15.7,
    "hopError": 0,
    "status": "İncelendi"
  }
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
  {
    "key": "stat",
    "name": "İstatistiksel Benzerlik",
    "value": 0.706,
    "desc": "Kanal bazında ortalama ve varyans uyumu"
  },
  {
    "key": "spec",
    "name": "Spektral Uyum",
    "value": 0.994,
    "desc": "FFT genlik spektrumu kosinüs benzerliği"
  },
  {
    "key": "phys",
    "name": "Fiziksel Tutarlılık",
    "value": 0.992,
    "desc": "Güç akışı denklemleri ve sınır kontrolü"
  },
  {
    "key": "div",
    "name": "Çeşitlilik",
    "value": 0.399,
    "desc": "Gerçek dağılımın kapsanma oranı"
  },
  {
    "key": "down",
    "name": "Aşağı-Akış Fayda Skoru",
    "value": 0.67,
    "desc": "TSTR: sentetikle eğit, gerçekle doğrula"
  }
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
  {
    "id": "SYN-0001",
    "cls": "Kısa Devre",
    "node": 120,
    "severity": 0.99,
    "coverage": 0.4,
    "quality": 0.731,
    "status": "Kabul"
  },
  {
    "id": "SYN-0002",
    "cls": "Hat Kopması",
    "node": 120,
    "severity": 0.99,
    "coverage": 0.45,
    "quality": 0.762,
    "status": "Kabul"
  },
  {
    "id": "SYN-0003",
    "cls": "Aşırı Yük",
    "node": 120,
    "severity": 1.0,
    "coverage": 0.36,
    "quality": 0.763,
    "status": "Kabul"
  },
  {
    "id": "SYN-0004",
    "cls": "Faz Dengesizliği",
    "node": 120,
    "severity": 0.98,
    "coverage": 0.39,
    "quality": 0.753,
    "status": "Kabul"
  }
];

export const SYNTH_CLASSES = [
  "Kısa Devre",
  "Hat Kopması",
  "Aşırı Yük",
  "Faz Dengesizliği"
];

/* ---------- deneyler (gerçek ablasyon merdiveni) ---------- */
export const MODELS = [
  "Baseline GNN",
  "+ Uzay-zamansal",
  "+ Fizik kaybı",
  "+ Sentetik artırım"
];

export const EXPERIMENT_BARS = [
  {
    "metric": "Makro F1 (test)",
    "Baseline GNN": 0.9,
    "+ Uzay-zamansal": 0.971,
    "+ Fizik kaybı": 0.96,
    "+ Sentetik artırım": 0.944
  },
  {
    "metric": "Düğüm Doğruluğu (test)",
    "Baseline GNN": 0.323,
    "+ Uzay-zamansal": 0.291,
    "+ Fizik kaybı": 0.512,
    "+ Sentetik artırım": 0.551
  },
  {
    "metric": "Görülmemiş Topoloji",
    "Baseline GNN": 0.183,
    "+ Uzay-zamansal": 0.221,
    "+ Fizik kaybı": 0.394,
    "+ Sentetik artırım": 0.408
  }
];

export const EXPERIMENT_LINES = [
  {
    "model": "Baseline GNN",
    "hop": 2.02,
    "violation": 42.1,
    "ece": 0.264
  },
  {
    "model": "+ Uzay-zamansal",
    "hop": 1.82,
    "violation": 50.0,
    "ece": 0.159
  },
  {
    "model": "+ Fizik kaybı",
    "hop": 1.48,
    "violation": 18.4,
    "ece": 0.174
  },
  {
    "model": "+ Sentetik artırım",
    "hop": 1.45,
    "violation": 22.4,
    "ece": 0.171
  }
];

export const HYPOTHESES = [
  {
    "id": "H1",
    "text": "Sentetik veri artırımı nadir sınıf F1'ini artırır. (ölçülen -3.8 puan)",
    "status": "Döngüde"
  },
  {
    "id": "H2",
    "text": "Fizik-bilgili kayıp görülmemiş topolojide başarıyı artırır. (ölçülen +17.3 puan)",
    "status": "Doğrulandı"
  },
  {
    "id": "H3",
    "text": "Sentetik veriyle daha az etiketle benzer başarı elde edilir. (ölçülen -7.1 puan)",
    "status": "Döngüde"
  },
  {
    "id": "H4",
    "text": "Fizik-bilgili kayıp imkânsız tahminleri azaltır. (ölçülen −27.6 puan)",
    "status": "Doğrulandı"
  }
] as const;

/* ---------- bileşenlerde gösterilen öne çıkan rakamlar ---------- */
export const EVIDENCE = {
  "primary": {
    "value": "%79,2",
    "caption": "doğru düğüm · tam sensör kapsaması"
  },
  "shiftFrom": "%22,1",
  "shiftDelta": "+17,3 puan",
  "shiftNote": "Fizik-bilgili kayıp, görülmemiş şebekede doğru düğümü bulma oranını iki katından fazlasına taşıdı.",
  "supporting": [
    {
      "value": "%40,8",
      "label": "Tüm kapsamalar · exact",
      "note": "Sensör bütçesi %30–100 arası karışık senaryolarda ortalama"
    },
    {
      "value": "%84,2",
      "label": "hop≤1 · tam kapsama",
      "note": "Bir komşu direk yakınına kadar isabet"
    }
  ],
  "boundary": [
    {
      "code": "H1",
      "value": "-3,8 puan",
      "label": "Sentetik kazanç",
      "note": "Nadir sınıfta ek performans henüz kanıtlanmadı; kota döngüde.",
      "tone": "neutral"
    },
    {
      "code": "H3",
      "value": "-7,1 puan",
      "label": "Yarım etiketle sentetiğin katkısı",
      "note": "Sentetik veri sınıflandırmayı düşürüyor — üretilen örneklerin tamamı arızalı, sağlıklı sınıfın payı azalıyor. Buna karşılık konumlandırmayı iyileştiriyor: yarım etiket + dengelenmiş sentetik, tam etiketli modelin konum başarısına ulaşıyor.",
      "tone": "negative"
    },
    {
      "code": "KPI",
      "value": "%79,2",
      "label": "Hedef karşılanmadı",
      "note": "Tam sensör kapsamasında hedefe yaklaşıldı ama aşılmadı; seyrek sensörde doğruluk belirgin düşer.",
      "tone": "warning"
    }
  ]
};
export const HERO_STAT = {
  "value": "%96,9",
  "label": "arıza tespit F1 · test"
};
export const ARCH_STAT = {
  "value": "%79,9",
  "label": "kaynak düğüm güveni"
};

/* ---------- veri-kalite eğrisi ----------
   Üretken artırımın fayda vermeye başladığı örnek eşiği. Nadir sınıfın
   sentetik verisi ölçüldüğünde şansın altında kaldı (0,464); nedeni o sınıfta
   yalnızca 12 gerçek örnek olmasıydı. Örnek sayısı değiştirilip eğri çıkarıldı. */
export interface CurvePoint {
  n: number;
  value: number;
  std: number;
  diversity: number;
  passes: boolean;
}

export const DATA_CURVE: {
  threshold: number;
  threshold_n: number | null;
  baseRare?: number;
  currentRare?: number | null;
  points: CurvePoint[];
} = {
  "threshold": 0.55,
  "threshold_n": 48,
  "baseRare": 12,
  "currentRare": 132,
  "points": [
    {
      "n": 12,
      "value": 0.455,
      "std": 0.008,
      "diversity": 0.266,
      "passes": false
    },
    {
      "n": 24,
      "value": 0.514,
      "std": 0.012,
      "diversity": 0.25,
      "passes": false
    },
    {
      "n": 48,
      "value": 0.566,
      "std": 0.003,
      "diversity": 0.289,
      "passes": true
    },
    {
      "n": 72,
      "value": 0.591,
      "std": 0.02,
      "diversity": 0.293,
      "passes": true
    },
    {
      "n": 96,
      "value": 0.604,
      "std": 0.026,
      "diversity": 0.302,
      "passes": true
    },
    {
      "n": 132,
      "value": 0.636,
      "std": 0.026,
      "diversity": 0.294,
      "passes": true
    }
  ]
};

/* ---------- ekip ---------- */
export const TEAM = [
  { name: "Ayşenisa Yaşar", role: "Makine Öğrenmesi ve Entegrasyon", icon: "ml" },
  { name: "Beyza Sağ", role: "Veri Tabanı ve Veri Yönetimi", icon: "db" },
  { name: "Yunus Emre Yazıcıoğlu", role: "Frontend ve Görselleştirme", icon: "ui" },
];

export const TECH_TAGS = [
  "PyTorch Geometric",
  "pandapower",
  "GATv2",
  "GRU",
  "PINN",
  "Koşullu VAE",
  "React",
  "TypeScript",
];
