import { useEffect, useState } from "react";
import { LogoMark } from "./icons";

const LINKS = [
  { href: "#demo", label: "Canlı Demo" },
  { href: "#platform", label: "Platform" },
  { href: "#mimari", label: "Mimari" },
  { href: "#deneyler", label: "Kanıt" },
  { href: "#ekip", label: "Ekip" },
];

export default function Navbar() {
  const [scrolled, setScrolled] = useState(false);
  const [open, setOpen] = useState(false);

  useEffect(() => {
    const onScroll = () => setScrolled(window.scrollY > 32);
    onScroll();
    window.addEventListener("scroll", onScroll, { passive: true });
    return () => window.removeEventListener("scroll", onScroll);
  }, []);

  useEffect(() => {
    if (!open) return;
    const onKeyDown = (event: KeyboardEvent) => {
      if (event.key === "Escape") setOpen(false);
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [open]);

  return (
    <header className="pointer-events-none fixed inset-x-0 top-3 z-50 px-3 md:top-4 md:px-5">
      <nav className={`nav-shell pointer-events-auto mx-auto max-w-[1240px] ${scrolled ? "is-scrolled" : ""}`}>
        <a href="#genel-bakis" className="flex min-w-0 items-center gap-3" aria-label="SENTINEL ana sayfa">
          <span className="nav-logo-mark flex h-9 w-9 items-center justify-center rounded-xl">
            <LogoMark size={25} />
          </span>
          <span className="font-display text-[15px] font-bold tracking-[0.34em] text-ink sm:text-base">SENTINEL</span>
        </a>

        <ul className="hidden items-center gap-0.5 xl:flex">
          {LINKS.map((link) => (
            <li key={link.href}>
              <a href={link.href} className="nav-link">
                {link.label}
              </a>
            </li>
          ))}
        </ul>

        <div className="hidden items-center gap-3 xl:flex">
          <span className="flex items-center gap-2 text-[9px] font-semibold uppercase tracking-[0.16em] text-muted">
            <i className="h-1.5 w-1.5 rounded-full bg-ok status-blip" />
            Sistem hazır
          </span>
          <a href="#demo" className="nav-cta">
            Modeli izle <span aria-hidden>↗</span>
          </a>
        </div>

        <button
          type="button"
          className="nav-menu-button xl:hidden"
          onClick={() => setOpen((value) => !value)}
          aria-label="Menüyü aç veya kapat"
          aria-expanded={open}
          aria-controls="mobile-navigation"
        >
          <svg width="19" height="19" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" aria-hidden>
            {open ? <path d="M5 5l14 14M19 5 5 19" /> : <path d="M4 7h16M4 12h16M4 17h16" />}
          </svg>
        </button>
      </nav>

      {open && (
        <div id="mobile-navigation" className="nav-mobile pointer-events-auto mx-auto mt-2 max-w-[1240px] xl:hidden">
          <ul className="grid gap-1">
            {LINKS.map((link) => (
              <li key={link.href}>
                <a href={link.href} onClick={() => setOpen(false)} className="block rounded-xl px-4 py-3 text-sm font-medium text-muted transition hover:bg-white/5 hover:text-sky">
                  {link.label}
                </a>
              </li>
            ))}
          </ul>
          <a href="#demo" onClick={() => setOpen(false)} className="btn-primary mt-3 w-full">
            Gerçek model kaydını aç <span aria-hidden>↗</span>
          </a>
        </div>
      )}
    </header>
  );
}
