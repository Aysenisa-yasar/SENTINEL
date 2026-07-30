import { useState } from "react";
import {
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { FAULT_ONSET_S, TIME_SERIES } from "../data/mockData";

const METRICS = Object.entries(TIME_SERIES).map(([key, v]) => ({ key, ...v }));

/** Sağ sütun: metrik seçmeli zaman serisi grafiği (arıza anı kırmızı kesikli çizgi). */
export default function TimeSeriesChart() {
  const [metric, setMetric] = useState("voltage");
  const m = TIME_SERIES[metric];

  return (
    <div className="panel flex flex-col p-4">
      <div className="label-caps mb-3">Zaman Serisi Ölçümler</div>
      <div className="mb-3 flex flex-wrap gap-1.5">
        {METRICS.map((x) => (
          <button
            key={x.key}
            onClick={() => setMetric(x.key)}
            aria-pressed={metric === x.key}
            className={`rounded-md border px-2.5 py-1 text-[10.5px] font-medium transition-all ${
              metric === x.key
                ? "border-primary/50 bg-primary/15 text-sky"
                : "border-edge bg-bg2/60 text-muted hover:text-ink"
            }`}
          >
            {x.label}
          </button>
        ))}
      </div>
      <div className="h-52">
        <ResponsiveContainer width="100%" height="100%">
          <LineChart data={m.data} margin={{ top: 6, right: 8, bottom: 0, left: -14 }}>
            <CartesianGrid stroke="rgba(32,200,246,0.08)" strokeDasharray="3 3" />
            <XAxis
              dataKey="t"
              tick={{ fill: "#7F9BAB", fontSize: 10 }}
              stroke="rgba(32,200,246,0.2)"
              unit=" sn"
            />
            <YAxis tick={{ fill: "#7F9BAB", fontSize: 10 }} stroke="rgba(32,200,246,0.2)" domain={["auto", "auto"]} />
            <Tooltip
              contentStyle={{
                background: "rgba(6,20,33,0.96)",
                border: "1px solid rgba(30,157,210,0.35)",
                borderRadius: 10,
                fontSize: 12,
                color: "#E5F4FA",
              }}
              labelFormatter={(t) => `t = ${t} sn`}
              formatter={(v: number, name: string) => [`${v.toLocaleString("tr-TR")} ${m.unit}`, name]}
            />
            <Legend wrapperStyle={{ fontSize: 11, color: "#7F9BAB" }} />
            <ReferenceLine
              x={FAULT_ONSET_S}
              stroke="#FF4E3D"
              strokeDasharray="5 4"
              label={{ value: "Arıza", fill: "#FF4E3D", fontSize: 10, position: "top" }}
            />
            <Line
              type="monotone"
              dataKey="faultNode"
              name="Düğüm 14 (arıza)"
              stroke="#FF8A32"
              strokeWidth={2}
              dot={false}
              animationDuration={900}
            />
            <Line
              type="monotone"
              dataKey="healthyNode"
              name="Düğüm 7 (sağlıklı)"
              stroke="#20C8F6"
              strokeWidth={1.6}
              dot={false}
              animationDuration={900}
            />
          </LineChart>
        </ResponsiveContainer>
      </div>
    </div>
  );
}
