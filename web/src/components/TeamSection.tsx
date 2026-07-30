import { TEAM } from "../data/mockData";
import { ChipIcon, DbIcon, GraphIcon, LayoutIcon } from "./icons";
import { Reveal, SectionHeader } from "./ui";

const ICONS: Record<string, (p: { className?: string }) => JSX.Element> = {
  ml: GraphIcon,
  db: DbIcon,
  ui: LayoutIcon,
  hw: ChipIcon,
};

/** Ekip: baş harf avatarlı, rol ikonlu sade kartlar. */
export default function TeamSection() {
  return (
    <section id="ekip" className="relative py-24">
      <div className="mx-auto max-w-6xl px-5">
        <SectionHeader
          tag="Ekip"
          title="SENTINEL'i inşa edenler"
          desc="Dört kişilik ekip; veriden donanıma uzanan uçtan uca bir platform geliştiriyor."
        />
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          {TEAM.map((t, i) => {
            const Icon = ICONS[t.icon];
            const initials = t.name
              .split(" ")
              .map((w) => w[0])
              .join("");
            return (
              <Reveal key={t.name} delay={i * 80}>
                <div className="panel panel-hover group h-full p-5 text-center">
                  <div className="mx-auto mb-4 flex h-16 w-16 items-center justify-center rounded-2xl border border-primary/30 bg-gradient-to-br from-primary/15 to-teal/10 font-['Manrope'] text-xl font-extrabold text-sky transition-transform duration-300 group-hover:scale-105">
                    {initials}
                  </div>
                  <h3 className="font-['Manrope'] text-[15px] font-bold">{t.name}</h3>
                  <div className="mt-2 flex items-center justify-center gap-2 text-[12px] text-muted">
                    <Icon className="h-4 w-4 text-teal" />
                    {t.role}
                  </div>
                </div>
              </Reveal>
            );
          })}
        </div>
      </div>
    </section>
  );
}
