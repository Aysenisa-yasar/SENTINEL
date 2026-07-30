import { LogoMark } from "./icons";

export default function Footer() {
  return (
    <footer className="border-t border-edge bg-bg2/40">
      <div className="mx-auto grid max-w-7xl gap-8 px-5 py-12 md:grid-cols-[1.4fr_1fr_1fr]">
        <div>
          <div className="flex items-center gap-3">
            <LogoMark size={26} />
            <span className="font-['Manrope'] text-base font-bold tracking-[0.3em]">SENTINEL</span>
          </div>
          <p className="mt-3 max-w-sm text-[12.5px] leading-relaxed text-muted">
            Sentetik Destekli, Fizik-Bilgili Şebeke Arıza Teşhis ve Konumlandırma Platformu.
            Arayüzdeki metrikler demo verisidir; nihai sonuçlar teknik raporda yayımlanır.
          </p>
        </div>
        <div>
          <div className="label-caps mb-3">Bölümler</div>
          <ul className="space-y-1.5 text-[12.5px] text-muted">
            {[
              ["#canli-panel", "Canlı Panel"],
              ["#platform", "FaultVerse"],
              ["#topofault", "TopoFault"],
              ["#mimari", "Sistem Mimarisi"],
              ["#deneyler", "Deneyler"],
              ["#demo", "Fiziksel Demo"],
            ].map(([href, label]) => (
              <li key={href}>
                <a href={href} className="transition-colors hover:text-sky">{label}</a>
              </li>
            ))}
          </ul>
        </div>
        <div>
          <div className="label-caps mb-3">Teknolojiler</div>
          <ul className="space-y-1.5 text-[12.5px] text-muted">
            <li>pandapower · PyTorch Geometric</li>
            <li>GRU · GATv2 · Conditional VAE</li>
            <li>Physics-Informed Loss · MC Dropout</li>
            <li>React · TypeScript · Tailwind CSS</li>
          </ul>
        </div>
      </div>
      <div className="border-t border-edge/60 py-4 text-center text-[11.5px] text-muted">
        © 2026 SENTINEL Ekibi — Staj projesi tanıtım sitesi
      </div>
    </footer>
  );
}
