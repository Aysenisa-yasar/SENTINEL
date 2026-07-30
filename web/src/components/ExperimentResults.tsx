import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { EXPERIMENT_BARS, EXPERIMENT_LINES, HYPOTHESES, MODELS } from "../data/mockData";
import { Reveal, SectionHeader } from "./ui";

const MODEL_COLORS = ["#7F9BAB", "#20C8F6", "#19E3D0", "#83E6FF"];

const tooltipStyle = {
  background: "rgba(6,20,33,0.96)",
  border: "1px solid rgba(30,157,210,0.35)",
  borderRadius: 10,
  fontSize: 12,
  color: "#E5F4FA",
};

/** Deneyler: model karşılaştırma grafikleri + hipotez kartları (demo verisi uyarılı). */
export default function ExperimentResults() {
  return (
    <section id="deneyler" className="relative py-24">
      <div className="mx-auto max-w-7xl px-5">
        <SectionHeader
          tag="Deneyler ve Performans"
          title="Dört model, tek soru: fizik ve sentetik veri ne katıyor?"
          desc="Ablasyon merdiveni; baseline'dan tam SENTINEL'e her katmanın katkısını ayrıştırır."
        />

        <Reveal className="mb-6 rounded-xl border border-warn/40 bg-warn/10 px-4 py-3 text-center text-[13px] font-medium text-warn">
          Gösterilen değerler kullanıcı arayüzü demonstrasyon verileridir. Nihai deney sonuçları model
          eğitiminden sonra güncellenecektir.
        </Reveal>

        <div className="grid gap-5 lg:grid-cols-2">
          {/* çubuk grafik */}
          <Reveal className="panel p-5">
            <div className="label-caps mb-4">Model Karşılaştırması — F1 ve Doğruluk</div>
            <div className="h-72">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={EXPERIMENT_BARS} margin={{ top: 4, right: 8, bottom: 0, left: -18 }}>
                  <CartesianGrid stroke="rgba(32,200,246,0.08)" strokeDasharray="3 3" />
                  <XAxis dataKey="metric" tick={{ fill: "#7F9BAB", fontSize: 11 }} stroke="rgba(32,200,246,0.2)" />
                  <YAxis domain={[0, 1]} tick={{ fill: "#7F9BAB", fontSize: 10 }} stroke="rgba(32,200,246,0.2)" />
                  <Tooltip contentStyle={tooltipStyle} cursor={{ fill: "rgba(32,200,246,0.05)" }} />
                  <Legend wrapperStyle={{ fontSize: 11 }} />
                  {MODELS.map((m, i) => (
                    <Bar key={m} dataKey={m} fill={MODEL_COLORS[i]} radius={[3, 3, 0, 0]} animationDuration={900} />
                  ))}
                </BarChart>
              </ResponsiveContainer>
            </div>
          </Reveal>

          {/* çizgi grafik */}
          <Reveal delay={100} className="panel p-5">
            <div className="label-caps mb-4">Hata ve Kalibrasyon Metrikleri</div>
            <div className="h-72">
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={EXPERIMENT_LINES} margin={{ top: 4, right: 8, bottom: 0, left: -18 }}>
                  <CartesianGrid stroke="rgba(32,200,246,0.08)" strokeDasharray="3 3" />
                  <XAxis
                    dataKey="model"
                    tick={{ fill: "#7F9BAB", fontSize: 9.5 }}
                    stroke="rgba(32,200,246,0.2)"
                    interval={0}
                    tickFormatter={(m: string) =>
                      ({ "Baseline GNN": "Baseline", "GRU + GATv2": "+GRU/GATv2", "GRU + GATv2 + Fizik": "+Fizik", "Tam SENTINEL": "SENTINEL" })[m] ?? m
                    }
                  />
                  <YAxis tick={{ fill: "#7F9BAB", fontSize: 10 }} stroke="rgba(32,200,246,0.2)" />
                  <Tooltip contentStyle={tooltipStyle} />
                  <Legend wrapperStyle={{ fontSize: 11 }} />
                  <Line type="monotone" dataKey="hop" name="Ortalama Hop Hatası" stroke="#20C8F6" strokeWidth={2} dot={{ r: 3.5 }} animationDuration={900} />
                  <Line type="monotone" dataKey="violation" name="Fizik İhlal Oranı (%)" stroke="#FF8A32" strokeWidth={2} dot={{ r: 3.5 }} animationDuration={900} />
                  <Line type="monotone" dataKey="ece" name="Kalibrasyon Hatası (ECE)" stroke="#19E3D0" strokeWidth={2} dot={{ r: 3.5 }} animationDuration={900} />
                </LineChart>
              </ResponsiveContainer>
            </div>
          </Reveal>
        </div>

        {/* hipotez kartları */}
        <div className="mt-6 grid gap-3.5 sm:grid-cols-2 lg:grid-cols-4">
          {HYPOTHESES.map((h, i) => (
            <Reveal key={h.id} delay={i * 80}>
              <div className="panel panel-hover h-full p-4.5 p-5">
                <div className="mb-2.5 flex items-center justify-between">
                  <span className="font-['Manrope'] text-xl font-extrabold text-primary">{h.id}</span>
                  <span className="inline-flex items-center gap-1.5 rounded-full border border-sky/30 bg-sky/10 px-2.5 py-0.5 text-[10.5px] font-semibold text-sky">
                    <span className="h-1.5 w-1.5 animate-pulse rounded-full bg-sky" />
                    {h.status}
                  </span>
                </div>
                <p className="text-[13px] leading-relaxed text-muted">{h.text}</p>
              </div>
            </Reveal>
          ))}
        </div>
      </div>
    </section>
  );
}
