import { useEffect, useState } from "react";
import { LogoMark } from "./icons";

const LINKS = [
  { href: "#genel-bakis", label: "Genel Bakış" },
  { href: "#platform", label: "Platform" },
  { href: "#mimari", label: "Sistem Mimarisi" },
  { href: "#deneyler", label: "Deneyler" },
  { href: "#demo", label: "Demo" },
  { href: "#ekip", label: "Ekip" },
];

export default function Navbar() {
  const [scrolled, setScrolled] = useState(false);
  const [open, setOpen] = useState(false);

  useEffect(() => {
    const onScroll = () => setScrolled(window.scrollY > 24);
    onScroll();
    window.addEventListener("scroll", onScroll, { passive: true });
    return () => window.removeEventListener("scroll", onScroll);
  }, []);

  return (
    <header
      className={`fixed inset-x-0 top-0 z-50 border-b transition-all duration-300 ${
        scrolled ? "border-edge bg-bg/80 backdrop-blur-md" : "border-transparent bg-transparent"
      }`}
    >
      <nav className="mx-auto flex max-w-7xl items-center justify-between px-5 py-3.5">
        <a href="#genel-bakis" className="flex items-center gap-3" aria-label="SENTINEL ana sayfa">
          <LogoMark />
          <span className="font-['Manrope'] text-lg font-bold tracking-[0.32em] text-ink">SENTINEL</span>
        </a>

        <ul className="hidden items-center gap-1 lg:flex">
          {LINKS.map((l) => (
            <li key={l.href}>
              <a
                href={l.href}
                className="rounded-lg px-3.5 py-2 text-sm text-muted transition-colors hover:bg-primary/10 hover:text-sky"
              >
                {l.label}
              </a>
            </li>
          ))}
        </ul>

        <div className="hidden items-center gap-3 lg:flex">
          <a href="#canli-panel" className="btn-primary !py-2 text-xs">Canlı Panel</a>
          <a href="#deneyler" className="btn-ghost !py-2 text-xs">Teknik Rapor</a>
        </div>

        <button
          className="rounded-lg border border-edge p-2 text-sky lg:hidden"
          onClick={() => setOpen((o) => !o)}
          aria-label="Menüyü aç/kapat"
          aria-expanded={open}
        >
          <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8">
            {open ? <path d="M5 5l14 14M19 5 5 19" /> : <path d="M4 7h16M4 12h16M4 17h16" />}
          </svg>
        </button>
      </nav>

      {open && (
        <div className="border-t border-edge bg-bg/95 px-5 py-4 backdrop-blur-md lg:hidden">
          <ul className="space-y-1">
            {LINKS.map((l) => (
              <li key={l.href}>
                <a
                  href={l.href}
                  onClick={() => setOpen(false)}
                  className="block rounded-lg px-3 py-2.5 text-sm text-muted hover:bg-primary/10 hover:text-sky"
                >
                  {l.label}
                </a>
              </li>
            ))}
          </ul>
          <div className="mt-3 flex gap-3">
            <a href="#canli-panel" onClick={() => setOpen(false)} className="btn-primary flex-1 text-xs">Canlı Panel</a>
            <a href="#deneyler" onClick={() => setOpen(false)} className="btn-ghost flex-1 text-xs">Teknik Rapor</a>
          </div>
        </div>
      )}
    </header>
  );
}
