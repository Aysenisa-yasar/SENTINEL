import { LogoMark } from "./icons";

const LINKS = [
  ["#genel-bakis", "Başlangıç"],
  ["#demo", "Canlı kanıt"],
  ["#platform", "Platform"],
  ["#mimari", "Mimari"],
  ["#deneyler", "Kanıtlar"],
];

export default function Footer() {
  return (
    <footer className="footer-modern">
      <div className="mx-auto max-w-7xl px-5 py-12 lg:px-8">
        <div className="grid items-end gap-10 border-b border-white/10 pb-10 md:grid-cols-[1fr_auto]">
          <div>
            <div className="flex items-center gap-3">
              <LogoMark size={28} />
              <span className="font-display text-base font-bold tracking-[0.32em]">SENTINEL</span>
            </div>
            <p className="mt-4 max-w-xl text-[13px] leading-6 text-muted">
              Sentetik destekli, fizik-bilgili şebeke arıza teşhis ve konumlandırma araştırma platformu.
            </p>
          </div>
          <nav aria-label="Alt menü" className="flex flex-wrap gap-x-6 gap-y-3 text-[12px] font-medium text-muted">
            {LINKS.map(([href, label]) => (
              <a key={href} href={href} className="transition hover:text-sky">{label}</a>
            ))}
          </nav>
        </div>
        <div className="flex flex-col gap-2 pt-6 text-[10px] uppercase tracking-[0.14em] text-muted/80 sm:flex-row sm:items-center sm:justify-between">
          <span>© 2026 SENTINEL</span>
          <span>Physics-informed grid intelligence / Research prototype</span>
        </div>
      </div>
    </footer>
  );
}
