import { ACTIVE_FAULT, CLASS_PROBS, NODES } from "../data/mockData";
import { BoltIcon } from "./icons";
import { ProgressBar, StatusDot } from "./ui";

/** Sol sütun: aktif arıza kartı + sınıf olasılıkları; düğüm seçiliyse düğüm detayı. */
export default function FaultDetails({ selected, onClose }: { selected: number | null; onClose: () => void }) {
  const node = selected != null ? NODES.find((n) => n.id === selected) : null;

  return (
    <div className="flex h-full flex-col gap-4">
      {/* aktif arıza */}
      <div className="panel panel-hover p-4">
        <div className="mb-3 flex items-center justify-between">
          <span className="label-caps">Arıza Sınıflandırması</span>
          <span className="flex items-center gap-1.5 rounded-md bg-crit/15 px-2 py-0.5 text-[10px] font-bold uppercase tracking-wider text-crit">
            <StatusDot status="Aktif" /> Aktif
          </span>
        </div>
        <div className="flex items-start gap-3">
          <div className="rounded-xl border border-crit/40 bg-crit/10 p-2.5">
            <BoltIcon className="h-6 w-6 text-crit" />
          </div>
          <div>
            <div className="font-['Manrope'] text-lg font-bold leading-tight">{ACTIVE_FAULT.type}</div>
            <div className="mt-0.5 text-xs text-muted">OG Fider · Düğüm {ACTIVE_FAULT.node}</div>
          </div>
        </div>
        <dl className="mt-4 space-y-2 text-[12.5px]">
          <InfoRow k="Konum" v={`Düğüm ${ACTIVE_FAULT.node}`} />
          <InfoRow k="Etkilenen Faz" v={ACTIVE_FAULT.phase} />
          <InfoRow k="Başlangıç Zamanı" v={ACTIVE_FAULT.start} />
          <InfoRow k="Arıza Direnci" v={ACTIVE_FAULT.resistance} />
          <InfoRow k="Şiddet" v={ACTIVE_FAULT.severity} tone="text-warn" />
          <InfoRow k="Güven" v={`%${ACTIVE_FAULT.confidence.toLocaleString("tr-TR")}`} tone="text-teal" />
        </dl>
        <p className="mt-3 rounded-lg border border-edge bg-bg2/60 p-2.5 text-[11.5px] leading-relaxed text-muted">
          {ACTIVE_FAULT.note}
        </p>
      </div>

      {/* sınıf olasılıkları */}
      <div className="panel panel-hover p-4">
        <div className="label-caps mb-3">Sınıf Olasılıkları</div>
        <div className="space-y-3">
          {CLASS_PROBS.map((c) => (
            <div key={c.name}>
              <div className="mb-1 flex items-center justify-between text-[12.5px]">
                <span className={c.tone === "crit" ? "font-semibold text-crit" : "text-muted"}>{c.name}</span>
                <span className={c.tone === "crit" ? "font-semibold text-ink" : "text-muted"}>
                  %{c.p.toLocaleString("tr-TR")}
                </span>
              </div>
              <ProgressBar value={c.p} tone={c.tone === "crit" ? "crit" : c.tone === "ok" ? "ok" : "primary"} />
            </div>
          ))}
        </div>
      </div>

      {/* seçili düğüm detayı */}
      {node && (
        <div className="panel border-teal/40 p-4">
          <div className="mb-3 flex items-center justify-between">
            <span className="label-caps !text-teal">Düğüm Detayı</span>
            <button onClick={onClose} aria-label="Detayı kapat" className="rounded-md border border-edge px-2 py-0.5 text-xs text-muted hover:text-ink">
              Kapat ✕
            </button>
          </div>
          <div className="mb-2 font-['Manrope'] text-lg font-bold">Düğüm {node.id}</div>
          <dl className="space-y-2 text-[12.5px]">
            <InfoRow k="Gerilim" v={`${node.v.toLocaleString("tr-TR")} pu`} />
            <InfoRow k="Aktif Güç" v={`${node.p.toLocaleString("tr-TR")} MW`} />
            <InfoRow k="Reaktif Güç" v={`${node.q.toLocaleString("tr-TR")} MVAr`} />
            <InfoRow k="Sensör Durumu" v={node.sensor ? "Çevrimiçi" : "Sensör Yok"} tone={node.sensor ? "text-ok" : "text-warn"} />
            <InfoRow k="Arıza Olasılığı" v={`%${(node.prob * 100).toLocaleString("tr-TR", { maximumFractionDigits: 1 })}`} tone={node.prob > 0.5 ? "text-crit" : undefined} />
            <InfoRow k="Kirchhoff Residüeli" v={`${node.residual.toLocaleString("tr-TR")} z`} tone={node.residual > 3 ? "text-crit" : undefined} />
          </dl>
        </div>
      )}
    </div>
  );
}

function InfoRow({ k, v, tone }: { k: string; v: string; tone?: string }) {
  return (
    <div className="flex items-center justify-between border-b border-edge/50 pb-1.5 last:border-0 last:pb-0">
      <dt className="text-muted">{k}</dt>
      <dd className={`font-medium ${tone ?? "text-ink"}`}>{v}</dd>
    </div>
  );
}
