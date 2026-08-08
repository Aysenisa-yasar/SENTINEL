import { TEAM } from "../data/mockData";
import { Reveal } from "./ui";

export default function TeamSection() {
  return (
    <section id="ekip" className="team-modern relative scroll-mt-24 overflow-hidden py-24 md:py-32">
      <div className="mx-auto grid max-w-7xl gap-14 px-5 lg:grid-cols-[0.78fr_1.22fr] lg:px-8">
        <Reveal className="max-w-xl">
          <div className="section-kicker">06 / Ekip</div>
          <h2 className="editorial-title mt-5">Tek bir model değil; disiplinler arası bir sistem.</h2>
          <p className="mt-6 max-w-lg text-[16px] leading-8 text-muted">
            SENTINEL; güç sistemi simülasyonu, veri yönetimi, makine öğrenmesi ve canlı ürün deneyimini
            aynı araştırma döngüsünde birleştiren dört kişilik bir ekip çalışmasıdır.
          </p>
          <div className="mt-10 flex items-center gap-3 text-[11px] font-semibold uppercase tracking-[0.17em] text-sky">
            <span className="h-px w-12 bg-primary/50" />
            Araştırmadan ürüne
          </div>
        </Reveal>

        <div className="team-roster">
          {TEAM.map((member, index) => (
            <Reveal key={member.name} delay={index * 70}>
              <article className="team-row group">
                <span className="font-mono text-[10px] text-primary/65">0{index + 1}</span>
                <div>
                  <h3 className="font-display text-xl font-semibold tracking-[-0.025em] text-ink md:text-2xl">{member.name}</h3>
                  <p className="mt-1.5 text-[13px] leading-6 text-muted">{member.role}</p>
                </div>
                <span className="team-row-mark" aria-hidden>↗</span>
              </article>
            </Reveal>
          ))}
        </div>
      </div>
    </section>
  );
}
