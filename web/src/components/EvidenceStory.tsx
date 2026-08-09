import { EVIDENCE } from "../data/mockData";
import DataCurve from "./DataCurve";

// Değerler gerçek koşu sonuçlarından gelir (scripts/export_web_data.py).
const supportingSignals = EVIDENCE.supporting;
const boundarySignals = EVIDENCE.boundary;

export default function EvidenceStory() {
  return (
    <section id="deneyler" className="evidence-scene" aria-labelledby="evidence-title">
      <div className="evidence-atmosphere" aria-hidden="true">
        <span className="evidence-orbit evidence-orbit-a" />
        <span className="evidence-orbit evidence-orbit-b" />
        <span className="evidence-glow" />
      </div>

      <div className="evidence-shell">
        <header className="evidence-heading">
          <div className="evidence-kicker">
            <span className="evidence-kicker-index">05</span>
            <span className="evidence-kicker-line" aria-hidden="true" />
            <span className="evidence-kicker-copy">Raporlanmış kanıt</span>
          </div>
          <h2 id="evidence-title" className="evidence-title">
            Model ilerledi.
            <span className="evidence-title-accent"> Gerçekler daha önemli.</span>
          </h2>
          <p className="evidence-intro">
            SENTINEL’in araştırma çıktısını yalnızca en parlak sonuçla değil, kazanmadığı
            koşullarla birlikte gösteriyoruz. Yüzdeler exact localization ölçümünü, yani
            arızanın doğru düğümde bulunmasını ifade eder.
          </p>
        </header>

        <div className="evidence-feature">
          <article className="evidence-lead">
            <div className="evidence-lead-meta">
              <span className="evidence-lead-tag">Physics package</span>
              <span className="evidence-lead-context">Unseen · exact localization</span>
            </div>

            <div className="evidence-lead-stage">
              <div className="evidence-primary-number">
                <span className="evidence-primary-value">{EVIDENCE.primary.value}</span>
                <span className="evidence-primary-caption">{EVIDENCE.primary.caption}</span>
              </div>

              <div
                className="evidence-shift"
                aria-label={`${EVIDENCE.shiftFrom} değerinden ${EVIDENCE.primary.value} değerine yükseliş`}
              >
                <span className="evidence-shift-origin">
                  <span className="evidence-shift-label">Başlangıç</span>
                  <span className="evidence-shift-value">≈ {EVIDENCE.shiftFrom}</span>
                </span>
                <span className="evidence-shift-motion" aria-hidden="true">
                  <span className="evidence-shift-track" />
                  <span className="evidence-shift-dot" />
                </span>
                <span className="evidence-shift-delta">
                  <span className="evidence-shift-label">Net etki</span>
                  <strong className="evidence-shift-value">{EVIDENCE.shiftDelta}</strong>
                </span>
              </div>
            </div>

            <p className="evidence-lead-note">{EVIDENCE.shiftNote}</p>
          </article>

          <aside className="evidence-support" aria-label="Destekleyici sonuçlar">
            <div className="evidence-support-heading">
              <span className="evidence-support-eyebrow">İki ayrı bakış</span>
              <p className="evidence-support-copy">
                Aynı sistemin farklı görünürlük koşullarındaki exact sonuçları.
              </p>
            </div>

            <div className="evidence-support-list">
              {supportingSignals.map((signal, index) => (
                <article className="evidence-signal" key={signal.label}>
                  <span className="evidence-signal-index">0{index + 1}</span>
                  <strong className="evidence-signal-value">{signal.value}</strong>
                  <div className="evidence-signal-body">
                    <h3 className="evidence-signal-label">{signal.label}</h3>
                    <p className="evidence-signal-note">{signal.note}</p>
                  </div>
                </article>
              ))}
            </div>
          </aside>
        </div>

        <div className="evidence-boundaries">
          <div className="evidence-boundary-heading">
            <span className="evidence-boundary-kicker">Sınır çizgisi</span>
            <h3 className="evidence-boundary-title">İddianın bittiği yer.</h3>
            <p className="evidence-boundary-copy">
              Tam sensör kapsamasında ürün hedefine yaklaşıldı ama aşılmadı; sonuçlar her
              hipotezde pozitif değil ve sensör seyrekleştikçe doğruluk belirgin düşüyor.
            </p>
          </div>

          <div className="evidence-boundary-list">
            {boundarySignals.map((signal) => (
              <article
                className={`evidence-boundary evidence-boundary-${signal.tone}`}
                key={signal.code}
              >
                <div className="evidence-boundary-topline">
                  <span className="evidence-boundary-code">{signal.code}</span>
                  <strong className="evidence-boundary-value">{signal.value}</strong>
                </div>
                <h4 className="evidence-boundary-label">{signal.label}</h4>
                <p className="evidence-boundary-note">{signal.note}</p>
              </article>
            ))}
          </div>
        </div>

        <DataCurve />

        <footer className="evidence-disclaimer">
          <span className="evidence-disclaimer-mark" aria-hidden="true">i</span>
          <div className="evidence-disclaimer-body">
            <strong className="evidence-disclaimer-title">Karar destek prototipi</strong>
            <p className="evidence-disclaimer-copy">
              SENTINEL bir koruma rölesi değildir; operatör değerlendirmesinin ve saha doğrulamasının
              yerini almaz. Bulgular araştırma kapsamındaki veri, topoloji ve deney koşullarıyla sınırlıdır.
            </p>
          </div>
          <span className="evidence-disclaimer-status">Röle değil</span>
        </footer>
      </div>
    </section>
  );
}
