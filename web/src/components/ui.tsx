import { ReactNode } from "react";
import { useCountUp, useReveal } from "../hooks";

export function Reveal({ children, className = "", delay = 0 }: { children: ReactNode; className?: string; delay?: number }) {
  const ref = useReveal();
  return (
    <div ref={ref} className={className} style={delay ? { transitionDelay: `${delay}ms` } : undefined}>
      {children}
    </div>
  );
}

export function SectionHeader({ tag, title, desc }: { tag: string; title: string; desc?: string }) {
  return (
    <Reveal className="mx-auto mb-12 max-w-3xl text-center">
      <div className="label-caps mb-3">{tag}</div>
      <h2 className="font-['Manrope'] text-3xl font-bold leading-tight tracking-tight md:text-4xl">{title}</h2>
      {desc && <p className="mt-4 text-[15px] leading-relaxed text-muted">{desc}</p>}
    </Reveal>
  );
}

export function StatCard({
  label,
  value,
  suffix = "",
  decimals = 0,
  tone,
}: {
  label: string;
  value: number;
  suffix?: string;
  decimals?: number;
  tone?: "warn";
}) {
  const { ref, value: v } = useCountUp(value, decimals);
  return (
    <div ref={ref} className="panel panel-hover px-4 py-3.5">
      <div className="text-[11px] font-medium uppercase tracking-wider text-muted">{label}</div>
      <div className={`mt-1 font-['Manrope'] text-2xl font-bold ${tone === "warn" ? "text-warn" : "text-ink"}`}>
        {suffix === "%" ? `%${v.toLocaleString("tr-TR", { minimumFractionDigits: decimals })}` : `${v.toLocaleString("tr-TR", { minimumFractionDigits: decimals })}${suffix}`}
      </div>
    </div>
  );
}

export function ProgressBar({ value, tone = "primary" }: { value: number; tone?: "primary" | "crit" | "ok" | "warn" }) {
  const colors: Record<string, string> = {
    primary: "bg-primary",
    crit: "bg-crit",
    ok: "bg-ok",
    warn: "bg-warn",
  };
  return (
    <div className="h-1.5 w-full overflow-hidden rounded-full bg-bg2">
      <div
        className={`h-full rounded-full ${colors[tone]} transition-all duration-1000`}
        style={{ width: `${Math.min(100, value)}%` }}
      />
    </div>
  );
}

export function StatusDot({ status }: { status: string }) {
  const map: Record<string, string> = {
    "Çevrimiçi": "bg-ok status-blip",
    "Gecikmeli": "bg-warn",
    "Veri Yok": "bg-crit",
    "Aktif": "bg-crit led-alarm",
    "İncelendi": "bg-primary",
    "Kapatıldı": "bg-muted",
    "Kabul": "bg-ok",
    "Red": "bg-crit",
  };
  return <span className={`inline-block h-2 w-2 rounded-full ${map[status] ?? "bg-muted"}`} aria-hidden />;
}

export function DemoBadge({ text = "Demo verisi" }: { text?: string }) {
  return (
    <span className="inline-flex items-center gap-1 rounded-md border border-warn/30 bg-warn/10 px-2 py-0.5 text-[10px] font-semibold uppercase tracking-wider text-warn">
      {text}
    </span>
  );
}
