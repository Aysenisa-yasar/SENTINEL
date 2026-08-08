import { useState } from "react";
import { EVENTS, KPIS, SENSORS } from "../data/mockData";
import FaultDetails from "./FaultDetails";
import GridTopology from "./GridTopology";
import TimeSeriesChart from "./TimeSeriesChart";
import { DemoBadge, Reveal, SectionHeader, StatCard, StatusDot } from "./ui";

/** Canlı kontrol paneli: KPI şeridi + 3 sütun + son olaylar tablosu. */
export default function LiveDashboard() {
  const [selected, setSelected] = useState<number | null>(null);

  return (
    <section id="canli-panel" className="product-dashboard relative scroll-mt-24 overflow-hidden py-24 md:py-28">
      <div className="mx-auto max-w-[1400px] px-5">
        <SectionHeader
          tag="02 / Operatör Arayüzü · Simülasyon"
          title="Şebekenin dijital ikizi, tek komuta yüzeyinde."
          desc="SCADA ölçümleri, yapay zekâ teşhisi ve fizik tutarlılık sinyalleri aynı operatör görünümünde birleşir. Bu bölüm ürün arayüzü simülasyonudur; doğrulanmış model kaydı üstteki canlı demoda yer alır."
        />

        {/* KPI şeridi */}
        <Reveal className="mb-5 grid grid-cols-2 gap-3 md:grid-cols-3 xl:grid-cols-6">
          {KPIS.map((k) => (
            <StatCard key={k.label} label={k.label} value={k.value} suffix={k.suffix} decimals={k.decimals ?? 0} tone={k.tone} />
          ))}
        </Reveal>

        {/* 3 sütun */}
        <Reveal className="grid min-w-0 gap-4 xl:grid-cols-[300px_minmax(0,1fr)_330px]">
          <div className="min-w-0">
            <FaultDetails selected={selected} onClose={() => setSelected(null)} />
          </div>

          <div className="min-h-[480px] min-w-0">
            <GridTopology selected={selected} onSelect={setSelected} />
          </div>

          <div className="flex min-w-0 flex-col gap-4">
            <TimeSeriesChart />
            <div className="panel p-4">
              <div className="label-caps mb-3">Sensör Durumu</div>
              <div className="grid grid-cols-2 gap-2.5">
                {SENSORS.map((s) => (
                  <div key={s.id} className="rounded-xl border border-edge bg-bg2/60 p-2.5 transition-colors hover:border-primary/40">
                    <div className="flex items-center justify-between">
                      <span className="text-[12px] font-bold text-sky">{s.id}</span>
                      <StatusDot status={s.status} />
                    </div>
                    <div className="mt-0.5 text-[10.5px] text-muted">{s.name}</div>
                    <div className="mt-1.5 flex items-center justify-between text-[10.5px]">
                      <span className="text-muted">Düğüm {s.node}</span>
                      <span
                        className={
                          s.status === "Çevrimiçi" ? "text-ok" : s.status === "Gecikmeli" ? "text-warn" : "text-crit"
                        }
                      >
                        {s.status}
                      </span>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          </div>
        </Reveal>

        {/* son olaylar */}
        <Reveal className="panel mt-4 overflow-hidden">
          <div className="flex items-center justify-between border-b border-edge px-4 py-3">
            <span className="label-caps">Son Olaylar</span>
            <DemoBadge />
          </div>
          <div className="overflow-x-auto" role="region" aria-label="Son arıza olayları tablosu" tabIndex={0}>
            <table className="w-full min-w-[760px] text-left text-[12.5px]">
              <thead>
                <tr className="border-b border-edge text-[11px] uppercase tracking-wider text-muted">
                  <th className="px-4 py-2.5 font-semibold">Zaman</th>
                  <th className="px-4 py-2.5 font-semibold">Arıza Türü</th>
                  <th className="px-4 py-2.5 font-semibold">Tahmin Edilen Düğüm</th>
                  <th className="px-4 py-2.5 font-semibold">Gerçek Düğüm</th>
                  <th className="px-4 py-2.5 font-semibold">Güven</th>
                  <th className="px-4 py-2.5 font-semibold">Hop Hatası</th>
                  <th className="px-4 py-2.5 font-semibold">Durum</th>
                </tr>
              </thead>
              <tbody>
                {EVENTS.map((e) => (
                  <tr key={e.time} className="border-b border-edge/40 transition-colors last:border-0 hover:bg-primary/5">
                    <td className="px-4 py-2.5 font-mono text-[12px] text-muted">{e.time}</td>
                    <td className={`px-4 py-2.5 font-medium ${e.status === "Aktif" ? "text-crit" : "text-ink"}`}>{e.type}</td>
                    <td className="px-4 py-2.5">{e.predicted}</td>
                    <td className="px-4 py-2.5">{e.actual}</td>
                    <td className="px-4 py-2.5 text-teal">%{e.confidence.toLocaleString("tr-TR")}</td>
                    <td className="px-4 py-2.5">{e.hopError}</td>
                    <td className="px-4 py-2.5">
                      <span className="inline-flex items-center gap-1.5">
                        <StatusDot status={e.status} />
                        <span className={e.status === "Aktif" ? "font-semibold text-crit" : "text-muted"}>{e.status}</span>
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Reveal>
      </div>
    </section>
  );
}
