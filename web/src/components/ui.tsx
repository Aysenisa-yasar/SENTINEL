import type { ReactNode } from "react";
import { useCountUp, useReveal } from "../hooks";

export function Reveal({ children, className = "", delay = 0 }: { children: ReactNode; className?: string; delay?: number }) {
  const ref = useReveal();
  return (
    <div ref={ref} className={`reveal ${className}`} style={delay ? { transitionDelay: `${delay}ms` } : undefined}>
      {children}
    </div>
  );
}

export function SectionHeader({ tag, title, desc }: { tag: string; title: string; desc?: string }) {
  return (
    <Reveal className="relative mx-auto mb-14 max-w-4xl text-center md:mb-16">
      <div className="mb-4 inline-flex items-center gap-3 text-[10px] font-semibold uppercase tracking-[0.24em] text-sky">
        <span className="h-px w-7 bg-gradient-to-r from-transparent to-primary/70" aria-hidden />
        {tag}
        <span className="h-px w-7 bg-gradient-to-l from-transparent to-primary/70" aria-hidden />
      </div>
      <h2 className="font-display text-4xl font-semibold leading-[1.06] tracking-[-0.04em] text-ink md:text-5xl lg:text-[56px]">{title}</h2>
      {desc && <p className="mx-auto mt-5 max-w-3xl text-[15px] leading-7 text-muted md:text-[16.5px] md:leading-8">{desc}</p>}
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
    <div ref={ref} className="panel panel-hover metric-surface px-4 py-4">
      <div className="text-[10px] font-semibold uppercase tracking-[0.14em] text-muted">{label}</div>
      <div className={`mt-1.5 font-display text-2xl font-semibold ${tone === "warn" ? "text-warn" : "text-ink"}`}>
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
    <div
      className="h-1.5 w-full overflow-hidden rounded-full bg-bg2"
      role="progressbar"
      aria-valuemin={0}
      aria-valuemax={100}
      aria-valuenow={Math.min(100, value)}
    >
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
    <span className="inline-flex items-center gap-1 rounded-full border border-warn/30 bg-warn/10 px-2.5 py-1 text-[9px] font-semibold uppercase tracking-[0.13em] text-warn shadow-[inset_0_1px_rgba(255,255,255,0.04)]">
      {text}
    </span>
  );
}
