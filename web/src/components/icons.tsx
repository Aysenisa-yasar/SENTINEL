/** Özgün SVG ikon seti — SENTINEL tasarım dili (ince çizgi, mavi/turkuaz). */

export function LogoMark({ size = 30 }: { size?: number }) {
  return (
    <svg width={size} height={size} viewBox="0 0 40 40" fill="none" aria-hidden>
      <polygon
        points="20,3 35,11.5 35,28.5 20,37 5,28.5 5,11.5"
        stroke="#20C8F6"
        strokeWidth="1.8"
        fill="rgba(32,200,246,0.06)"
      />
      <circle cx="20" cy="20" r="3.2" fill="#19E3D0" />
      <circle cx="12" cy="14" r="1.8" fill="#20C8F6" />
      <circle cx="28" cy="14" r="1.8" fill="#20C8F6" />
      <circle cx="14" cy="28" r="1.8" fill="#20C8F6" />
      <circle cx="27" cy="27" r="1.8" fill="#20C8F6" />
      <path
        d="M12 14 L20 20 L28 14 M14 28 L20 20 L27 27"
        stroke="#20C8F6"
        strokeWidth="1.1"
        opacity="0.7"
      />
    </svg>
  );
}

const stroke = { stroke: "currentColor", strokeWidth: 1.6, fill: "none", strokeLinecap: "round" as const, strokeLinejoin: "round" as const };

export function BoltIcon({ className = "" }: { className?: string }) {
  return (
    <svg viewBox="0 0 24 24" className={className} aria-hidden>
      <path d="M13 2 5 13h5l-1 9 8-11h-5l1-9z" {...stroke} />
    </svg>
  );
}

export function HexCubeIcon({ className = "" }: { className?: string }) {
  return (
    <svg viewBox="0 0 24 24" className={className} aria-hidden>
      <path d="M12 2.5 20 7v10l-8 4.5L4 17V7l8-4.5z" {...stroke} />
      <path d="M4 7l8 4.5L20 7M12 11.5V21.5" {...stroke} opacity={0.7} />
    </svg>
  );
}

export function GraphIcon({ className = "" }: { className?: string }) {
  return (
    <svg viewBox="0 0 24 24" className={className} aria-hidden>
      <circle cx="5" cy="6" r="2.2" {...stroke} />
      <circle cx="19" cy="5" r="2.2" {...stroke} />
      <circle cx="12" cy="12" r="2.4" {...stroke} />
      <circle cx="5" cy="19" r="2.2" {...stroke} />
      <circle cx="19" cy="18" r="2.2" {...stroke} />
      <path d="M7 7.2 10 10.4M14 10.6 17.2 6.4M7 17.6 9.8 13.8M14.2 13.6 17.2 16.6" {...stroke} opacity={0.75} />
    </svg>
  );
}

export function WaveIcon({ className = "" }: { className?: string }) {
  return (
    <svg viewBox="0 0 24 24" className={className} aria-hidden>
      <path d="M2 12h3l2-6 3 12 3-14 3 12 2-4h4" {...stroke} />
    </svg>
  );
}

export function ShieldIcon({ className = "" }: { className?: string }) {
  return (
    <svg viewBox="0 0 24 24" className={className} aria-hidden>
      <path d="M12 3 20 6v6c0 4.5-3.2 7.6-8 9-4.8-1.4-8-4.5-8-9V6l8-3z" {...stroke} />
      <path d="m8.6 12 2.3 2.3 4.5-4.6" {...stroke} />
    </svg>
  );
}

export function ChipIcon({ className = "" }: { className?: string }) {
  return (
    <svg viewBox="0 0 24 24" className={className} aria-hidden>
      <rect x="6" y="6" width="12" height="12" rx="2" {...stroke} />
      <rect x="9.5" y="9.5" width="5" height="5" rx="1" {...stroke} opacity={0.75} />
      <path d="M9 2v4M15 2v4M9 18v4M15 18v4M2 9h4M2 15h4M18 9h4M18 15h4" {...stroke} />
    </svg>
  );
}

export function DbIcon({ className = "" }: { className?: string }) {
  return (
    <svg viewBox="0 0 24 24" className={className} aria-hidden>
      <ellipse cx="12" cy="5.5" rx="7.5" ry="3" {...stroke} />
      <path d="M4.5 5.5v13c0 1.7 3.4 3 7.5 3s7.5-1.3 7.5-3v-13M4.5 12c0 1.7 3.4 3 7.5 3s7.5-1.3 7.5-3" {...stroke} />
    </svg>
  );
}

export function LayoutIcon({ className = "" }: { className?: string }) {
  return (
    <svg viewBox="0 0 24 24" className={className} aria-hidden>
      <rect x="3" y="4" width="18" height="16" rx="2.5" {...stroke} />
      <path d="M3 9.5h18M10 9.5V20" {...stroke} />
    </svg>
  );
}

export function TransformerIcon({ className = "" }: { className?: string }) {
  return (
    <svg viewBox="0 0 24 24" className={className} aria-hidden>
      <circle cx="9" cy="12" r="5" {...stroke} />
      <circle cx="15" cy="12" r="5" {...stroke} opacity={0.8} />
    </svg>
  );
}

export function TargetIcon({ className = "" }: { className?: string }) {
  return (
    <svg viewBox="0 0 24 24" className={className} aria-hidden>
      <circle cx="12" cy="12" r="8.5" {...stroke} />
      <circle cx="12" cy="12" r="4.5" {...stroke} opacity={0.8} />
      <circle cx="12" cy="12" r="1.2" fill="currentColor" stroke="none" />
    </svg>
  );
}

export function GaugeIcon({ className = "" }: { className?: string }) {
  return (
    <svg viewBox="0 0 24 24" className={className} aria-hidden>
      <path d="M4 17a8.5 8.5 0 1 1 16 0" {...stroke} />
      <path d="M12 13.5 16 9" {...stroke} />
      <circle cx="12" cy="14" r="1.4" fill="currentColor" stroke="none" />
    </svg>
  );
}

export function LoopIcon({ className = "" }: { className?: string }) {
  return (
    <svg viewBox="0 0 24 24" className={className} aria-hidden>
      <path d="M4 12a8 8 0 0 1 13.6-5.7M20 12a8 8 0 0 1-13.6 5.7" {...stroke} />
      <path d="M17.5 2.5v4h-4M6.5 21.5v-4h4" {...stroke} />
    </svg>
  );
}
