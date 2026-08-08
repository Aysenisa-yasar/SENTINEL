const faultverseConditions = ["Arıza türü", "Hedef düğüm", "Şiddet", "Sensör kapsamı"];

const qualityGates = [
  ["01", "İstatistiksel", "Dağılım uyumu"],
  ["02", "Spektral", "Sinyal karakteri"],
  ["03", "Fiziksel", "Şebeke kuralları"],
  ["04", "Çeşitlilik", "Tekrar kontrolü"],
  ["05", "Aşağı akış", "Modele katkı"],
];

const topofaultOutputs = ["Kaynak düğüm", "Arıza türü", "Şiddet", "Belirsizlik"];

/**
 * SENTINEL'in iki tamamlayıcı motorunu, klasik dashboard dili yerine
 * iki editoryal ürün sahnesi ve aralarındaki kapalı döngü üzerinden anlatır.
 */
export default function PlatformStory() {
  return (
    <section id="platform" className="platform-story" aria-labelledby="platform-story-title">
      <div className="platform-story__ambient" aria-hidden="true" />

      <header className="platform-story__intro">
        <div className="platform-story__index" aria-hidden="true">
          <span>02</span>
          <i />
          <span>03</span>
        </div>
        <div className="platform-story__intro-copy">
          <p className="platform-kicker">
            <span className="platform-kicker__pulse" aria-hidden="true" />
            İki motor · tek öğrenme döngüsü
          </p>
          <h2 id="platform-story-title" className="platform-story__title">
            Önce olasılığı üretir.
            <br />
            Sonra <em>izini sürer.</em>
          </h2>
          <p className="platform-story__lede">
            SENTINEL, nadir arıza senaryolarını çoğaltan FaultVerse ile şebekenin uzay-zamansal
            izlerini okuyan TopoFault&apos;u aynı sistemde buluşturur. Biri modelin görmediğini üretir;
            diğeri bu örüntünün ağ üzerindeki kaynağını arar.
          </p>
        </div>
        <p className="platform-story__side-note" aria-label="Sistem özeti">
          <span>Üret</span>
          <span>Doğrula</span>
          <span>Konumlandır</span>
          <span>Geri besle</span>
        </p>
      </header>

      <article className="platform-scene platform-scene--faultverse" aria-labelledby="faultverse-title">
        <div className="platform-scene__halo" aria-hidden="true" />
        <div className="platform-scene__masthead">
          <p className="platform-scene__number">01</p>
          <div className="platform-scene__identity">
            <p className="platform-scene__label">FaultVerse / Sentetik veri motoru</p>
            <h3 id="faultverse-title" className="platform-scene__title">
              Arızayı beklemek yerine,
              <br />
              <span>kontrollü biçimde prova eder.</span>
            </h3>
          </div>
          <p className="platform-scene__summary">
            Pandapower tabanlı fizik simülasyonlarından başlayan süreç, koşullu VAE ile nadir
            senaryoları genişletir. Amaç yalnızca daha fazla veri değil; koşulu bilinen, denetlenebilir
            eğitim örnekleri üretmektir.
          </p>
        </div>

        <div className="platform-bento platform-bento--faultverse">
          <figure className="platform-bento__hero platform-forge" aria-labelledby="faultverse-figure-title">
            <figcaption className="platform-figure__caption">
              <span id="faultverse-figure-title">Koşullu üretim uzayı</span>
              <span className="platform-figure__status">
                <i aria-hidden="true" /> Fizik referanslı
              </span>
            </figcaption>

            <svg
              className="platform-forge__visual"
              viewBox="0 0 760 510"
              role="img"
              aria-label="Fizik simülasyonundan koşullu sentetik arıza örneklerine uzanan soyut üretim sahnesi"
            >
              <defs>
                <radialGradient id="platform-forge-core" cx="50%" cy="50%" r="55%">
                  <stop offset="0" stopColor="#e9fff9" stopOpacity="0.96" />
                  <stop offset="0.18" stopColor="#66fbd0" stopOpacity="0.9" />
                  <stop offset="0.55" stopColor="#26b8f4" stopOpacity="0.26" />
                  <stop offset="1" stopColor="#26b8f4" stopOpacity="0" />
                </radialGradient>
                <linearGradient id="platform-forge-line" x1="0" y1="0" x2="1" y2="1">
                  <stop stopColor="#65ffd5" />
                  <stop offset="0.52" stopColor="#4dc7ff" />
                  <stop offset="1" stopColor="#846cff" />
                </linearGradient>
                <filter id="platform-forge-blur" x="-50%" y="-50%" width="200%" height="200%">
                  <feGaussianBlur stdDeviation="16" />
                </filter>
              </defs>

              <g className="platform-forge__grid" opacity="0.22">
                {Array.from({ length: 11 }, (_, index) => (
                  <line key={`fv-v-${index}`} x1={80 + index * 60} y1="58" x2={80 + index * 60} y2="452" />
                ))}
                {Array.from({ length: 7 }, (_, index) => (
                  <line key={`fv-h-${index}`} x1="70" y1={74 + index * 62} x2="690" y2={74 + index * 62} />
                ))}
              </g>

              <ellipse
                className="platform-forge__aura"
                cx="380"
                cy="257"
                rx="180"
                ry="142"
                fill="url(#platform-forge-core)"
                filter="url(#platform-forge-blur)"
                opacity="0.58"
              />

              <g className="platform-forge__orbits" fill="none">
                <ellipse cx="380" cy="257" rx="218" ry="92" transform="rotate(-18 380 257)" />
                <ellipse cx="380" cy="257" rx="194" ry="116" transform="rotate(34 380 257)" />
                <ellipse cx="380" cy="257" rx="132" ry="180" transform="rotate(76 380 257)" />
              </g>

              <g className="platform-forge__ribbons" fill="none" stroke="url(#platform-forge-line)">
                <path d="M111 316C181 156 280 134 377 246S575 392 660 205" />
                <path d="M101 222C202 357 296 351 381 257S563 135 667 296" />
                <path d="M160 390C247 313 269 164 383 172S505 342 608 357" />
              </g>

              <g className="platform-forge__core">
                <circle cx="380" cy="257" r="72" fill="url(#platform-forge-core)" />
                <circle cx="380" cy="257" r="43" fill="none" />
                <path d="M380 218l34 19v39l-34 20-34-20v-39z" fill="none" />
                <circle cx="380" cy="257" r="8" />
              </g>

              <g className="platform-forge__samples">
                {[
                  [155, 187, "A"],
                  [603, 164, "B"],
                  [622, 348, "C"],
                  [223, 396, "D"],
                ].map(([x, y, label]) => (
                  <g key={label} transform={`translate(${x} ${y})`}>
                    <circle r="18" />
                    <circle r="4" />
                    <text y="38" textAnchor="middle">{label}</text>
                  </g>
                ))}
              </g>

              <g className="platform-forge__axis">
                <text x="72" y="37">PHYSICAL SEED</text>
                <text x="688" y="478" textAnchor="end">SYNTHETIC LATENT FIELD</text>
              </g>
            </svg>

            <div className="platform-forge__conditions" aria-label="Üretim koşulları">
              <span className="platform-forge__condition-lead">c =</span>
              {faultverseConditions.map((condition) => (
                <span className="platform-forge__condition" key={condition}>{condition}</span>
              ))}
            </div>
          </figure>

          <section className="platform-bento__card platform-bento__card--origin" aria-labelledby="faultverse-origin-title">
            <div className="platform-card__icon" aria-hidden="true">
              <OriginIcon />
            </div>
            <p className="platform-card__eyebrow">Kaynak / fizik</p>
            <h4 id="faultverse-origin-title" className="platform-card__title">Önce şebeke konuşur.</h4>
            <p className="platform-card__text">
              Üç fazlı simülasyon; gerilim, güç akışı ve simetrikli bileşen imzalarını üretim hattının
              referansı yapar.
            </p>
            <p className="platform-card__annotation">Pandapower · runpp_3ph · IEC 60909</p>
          </section>

          <section className="platform-bento__card platform-bento__card--quality" aria-labelledby="quality-gates-title">
            <div className="platform-card__icon" aria-hidden="true">
              <QualityIcon />
            </div>
            <p className="platform-card__eyebrow">Kalite protokolü</p>
            <h4 id="quality-gates-title" className="platform-card__title">Beş kapıdan geçmeyen veri, eğitime girmez.</h4>
            <ol className="platform-quality-list">
              {qualityGates.map(([number, name, detail]) => (
                <li className="platform-quality-list__item" key={number}>
                  <span className="platform-quality-list__number">{number}</span>
                  <span className="platform-quality-list__name">{name}</span>
                  <span className="platform-quality-list__detail">{detail}</span>
                </li>
              ))}
            </ol>
          </section>

          <aside className="platform-bento__quote platform-bento__quote--faultverse">
            <span className="platform-quote__mark" aria-hidden="true">“</span>
            <p>
              Daha çok örnek değil.
              <br />
              <strong>Daha anlamlı karşı-örnek.</strong>
            </p>
            <span className="platform-quote__foot">FaultVerse ilkesi</span>
          </aside>
        </div>
      </article>

      <div className="platform-loop" aria-label="FaultVerse ve TopoFault kapalı öğrenme döngüsü">
        <div className="platform-loop__rail" aria-hidden="true">
          <i />
        </div>
        <div className="platform-loop__copy">
          <span className="platform-loop__icon" aria-hidden="true"><LoopIcon /></span>
          <p className="platform-loop__eyebrow">Kapalı öğrenme döngüsü</p>
          <p className="platform-loop__title">Zayıf sınıf görünür olur. Üretim kotası oraya döner.</p>
          <p className="platform-loop__text">
            Tasarlanan geri besleme hattında TopoFault&apos;un sınıf bazlı doğrulama F1&apos;i, FaultVerse&apos;in
            bir sonraki üretim önceliğini belirler.
          </p>
        </div>
        <div className="platform-loop__formula" aria-label="Kapalı döngü adımları">
          <span>F1 ↓</span>
          <i aria-hidden="true">→</i>
          <span>Üretim kotası ↑</span>
          <i aria-hidden="true">→</i>
          <span>Yeniden eğitim</span>
        </div>
      </div>

      <article id="topofault" className="platform-scene platform-scene--topofault" aria-labelledby="topofault-title">
        <div className="platform-scene__halo" aria-hidden="true" />
        <div className="platform-scene__masthead platform-scene__masthead--reverse">
          <p className="platform-scene__number">02</p>
          <div className="platform-scene__identity">
            <p className="platform-scene__label">TopoFault / Graf tabanlı teşhis</p>
            <h3 id="topofault-title" className="platform-scene__title">
              Haritayı ezberlemez.
              <br />
              <span>Arızanın bıraktığı izi izler.</span>
            </h3>
          </div>
          <p className="platform-scene__summary">
            GRU zamandaki değişimi, GATv2 ise komşu düğümlerde yayılan etkiyi okur. Kirchhoff
            residüeli tahmini fiziksel tutarlılığa iter; MC-dropout belirsizlik için ayrı bir sinyal üretir.
          </p>
        </div>

        <div className="platform-bento platform-bento--topofault">
          <figure className="platform-bento__hero platform-trace" aria-labelledby="topofault-figure-title">
            <figcaption className="platform-figure__caption">
              <span id="topofault-figure-title">Uzay-zamansal dikkat izi</span>
              <span className="platform-figure__status platform-figure__status--amber">
                <i aria-hidden="true" /> Düğüm 22 / aday
              </span>
            </figcaption>

            <svg
              className="platform-trace__visual"
              viewBox="0 0 780 510"
              role="img"
              aria-label="GRU ve GATv2 katmanlarında düğüm 22'ye yoğunlaşan graf dikkat izi"
            >
              <defs>
                <linearGradient id="platform-trace-edge" x1="0" y1="0" x2="1" y2="0">
                  <stop stopColor="#37d8ff" stopOpacity="0.12" />
                  <stop offset="0.55" stopColor="#54f7d0" stopOpacity="0.7" />
                  <stop offset="1" stopColor="#ff9f59" stopOpacity="0.95" />
                </linearGradient>
                <radialGradient id="platform-trace-fault" cx="50%" cy="50%" r="50%">
                  <stop offset="0" stopColor="#fff4d9" />
                  <stop offset="0.22" stopColor="#ffb35c" />
                  <stop offset="0.64" stopColor="#ff604d" stopOpacity="0.38" />
                  <stop offset="1" stopColor="#ff604d" stopOpacity="0" />
                </radialGradient>
                <filter id="platform-trace-glow" x="-80%" y="-80%" width="260%" height="260%">
                  <feGaussianBlur stdDeviation="11" />
                </filter>
              </defs>

              <g className="platform-trace__contours" fill="none">
                <path d="M56 406C164 361 235 390 316 326s160-93 246-42 111 39 163-2" />
                <path d="M51 333C151 285 218 333 304 253s183-98 267-31 112 28 154-27" />
                <path d="M48 256C142 219 216 246 296 181s175-75 264-21 119 8 163-31" />
                <path d="M54 178C143 147 219 163 291 115s174-52 258-14 123-8 166-38" />
              </g>

              <g className="platform-trace__edges" fill="none">
                <path d="M84 371L166 326L239 351L319 282L403 305L486 236L567 264L654 192L713 222" />
                <path d="M84 371L156 229L239 351L321 180L403 305L490 143L567 264L650 105L713 222" />
                <path d="M156 229L231 151L321 180L404 111L490 143L571 84L650 105" />
                <path d="M166 326L156 229M239 351L231 151M319 282L321 180M403 305L404 111M486 236L490 143M567 264L571 84M654 192L650 105" />
              </g>

              <path className="platform-trace__hot-path" d="M84 371L166 326L239 351L319 282L403 305L486 236L567 264L654 192" fill="none" stroke="url(#platform-trace-edge)" />

              <g className="platform-trace__nodes">
                {[
                  [84, 371, 1], [166, 326, 4], [239, 351, 7], [319, 282, 10],
                  [403, 305, 13], [486, 236, 16], [567, 264, 19], [654, 192, 22], [713, 222, 25],
                  [156, 229, 3], [231, 151, 6], [321, 180, 9], [404, 111, 12],
                  [490, 143, 15], [571, 84, 18], [650, 105, 21],
                ].map(([x, y, node]) => {
                  const isFault = node === 22;
                  return (
                    <g key={node} className={isFault ? "platform-trace__node platform-trace__node--fault" : "platform-trace__node"} transform={`translate(${x} ${y})`}>
                      {isFault && <circle className="platform-trace__fault-glow" r="44" fill="url(#platform-trace-fault)" filter="url(#platform-trace-glow)" />}
                      {isFault && <circle className="platform-trace__fault-ring" r="26" fill="none" />}
                      <circle className="platform-trace__node-core" r={isFault ? 10 : 6} />
                      <text x={isFault ? 18 : 0} y={isFault ? -14 : -13} textAnchor={isFault ? "start" : "middle"}>{node}</text>
                    </g>
                  );
                })}
              </g>

              <g className="platform-trace__timeline">
                <line x1="77" y1="456" x2="713" y2="456" />
                <circle cx="77" cy="456" r="3" />
                <circle cx="395" cy="456" r="3" />
                <circle cx="713" cy="456" r="3" />
                <text x="77" y="482">t − 12</text>
                <text x="395" y="482" textAnchor="middle">GRU / temporal context</text>
                <text x="713" y="482" textAnchor="end">t</text>
              </g>
            </svg>

            <div className="platform-trace__outputs" aria-label="TopoFault tahmin çıktıları">
              <span className="platform-trace__output-lead">Çıktı</span>
              {topofaultOutputs.map((output) => (
                <span className="platform-trace__output" key={output}>{output}</span>
              ))}
            </div>
          </figure>

          <section className="platform-bento__card platform-bento__card--temporal" aria-labelledby="temporal-title">
            <div className="platform-card__icon" aria-hidden="true"><TemporalIcon /></div>
            <p className="platform-card__eyebrow">Zaman / GRU</p>
            <h4 id="temporal-title" className="platform-card__title">Tek kareye değil, değişimin yönüne bakar.</h4>
            <p className="platform-card__text">
              Ölçüm penceresindeki gerilim ve güç akışı değişimleri, anlık gürültüden ayrılabilen zamansal
              bir temsile dönüşür.
            </p>
          </section>

          <section className="platform-bento__card platform-bento__card--physics" aria-labelledby="physics-title">
            <div className="platform-card__icon" aria-hidden="true"><PhysicsIcon /></div>
            <p className="platform-card__eyebrow">Fizik / tutarlılık</p>
            <h4 id="physics-title" className="platform-card__title">Tahmin, şebeke yasalarıyla pazarlık edemez.</h4>
            <div className="platform-equation" aria-label="Toplam kayıp fonksiyonu">
              <span>L</span><sub>total</sub>
              <i>=</i>
              <span>L</span><sub>data</sub>
              <i>+</i>
              <span>λ₁L</span><sub>physics</sub>
              <i>+</i>
              <span>λ₂L</span><sub>topology</sub>
            </div>
            <p className="platform-card__text">
              Kirchhoff ve güç dengesi ihlalleri ile graf komşuluğu, veri kaybının yanında ek eğitim
              sinyali olarak kullanılır.
            </p>
          </section>

          <section className="platform-bento__card platform-bento__card--transfer" aria-labelledby="transfer-title">
            <p className="platform-card__eyebrow">Deney kurgusu / indüktif test</p>
            <h4 id="transfer-title" className="platform-card__title">Bir şebekede öğren. Başka bir şebekede sınan.</h4>
            <div className="platform-transfer" aria-label="IEEE 33 bus eğitiminden CIGRE MV testine geçiş">
              <div className="platform-transfer__network">
                <NetworkIcon />
                <span>Eğitim</span>
                <strong>IEEE 33-bus</strong>
              </div>
              <span className="platform-transfer__arrow" aria-hidden="true">→</span>
              <div className="platform-transfer__network platform-transfer__network--test">
                <NetworkIcon />
                <span>Görülmemiş test</span>
                <strong>CIGRE MV</strong>
              </div>
            </div>
            <p className="platform-card__annotation">
              Bu ifade deney tasarımını anlatır; başarı sonucu değildir.
            </p>
          </section>

          <aside className="platform-bento__quote platform-bento__quote--topofault">
            <span className="platform-quote__mark" aria-hidden="true">“</span>
            <p>
              Alarmın nerede göründüğünü değil,
              <br />
              <strong>nereden başladığını sorar.</strong>
            </p>
            <span className="platform-quote__foot">TopoFault ilkesi</span>
          </aside>
        </div>
      </article>

      <footer className="platform-story__outro">
        <p className="platform-story__outro-kicker">SENTINEL / Sistem fikri</p>
        <p className="platform-story__outro-title">
          Veri üretimi ile teşhis arasında dosya aktarımı değil,
          <span> öğrenen bir ilişki.</span>
        </p>
        <a className="platform-story__outro-link" href="#mimari">
          Uçtan uca mimariyi izle
          <ArrowIcon />
        </a>
      </footer>
    </section>
  );
}

function OriginIcon() {
  return (
    <svg viewBox="0 0 32 32" focusable="false">
      <path d="M5 22.5 11.5 9l6 14L23 12l4 10.5" />
      <path d="M4 25h24" />
      <circle cx="11.5" cy="9" r="2" />
      <circle cx="17.5" cy="23" r="2" />
      <circle cx="23" cy="12" r="2" />
    </svg>
  );
}

function QualityIcon() {
  return (
    <svg viewBox="0 0 32 32" focusable="false">
      <path d="M16 3.5 27 8v7.4c0 6.4-4.2 10.7-11 13.1C9.2 26.1 5 21.8 5 15.4V8z" />
      <path d="m10.5 16 3.6 3.5 7.5-8" />
    </svg>
  );
}

function LoopIcon() {
  return (
    <svg viewBox="0 0 32 32" focusable="false">
      <path d="M25.5 11.5A10.5 10.5 0 0 0 7.2 8L4.5 11" />
      <path d="M4.5 5.5V11H10" />
      <path d="M6.5 20.5A10.5 10.5 0 0 0 24.8 24l2.7-3" />
      <path d="M27.5 26.5V21H22" />
    </svg>
  );
}

function TemporalIcon() {
  return (
    <svg viewBox="0 0 32 32" focusable="false">
      <circle cx="16" cy="16" r="11.5" />
      <path d="M16 9v7.5l5 3" />
      <path d="M4 16H1.5M30.5 16H28" />
    </svg>
  );
}

function PhysicsIcon() {
  return (
    <svg viewBox="0 0 32 32" focusable="false">
      <path d="M16 4v24M5.5 10h21M8.5 10 5 18h7zM23.5 10 20 18h7z" />
      <path d="M11 28h10" />
    </svg>
  );
}

function NetworkIcon() {
  return (
    <svg viewBox="0 0 48 32" focusable="false" aria-hidden="true">
      <path d="M5 16h10l6-9 8 18 6-9h8" />
      <circle cx="5" cy="16" r="2.5" />
      <circle cx="15" cy="16" r="2.5" />
      <circle cx="21" cy="7" r="2.5" />
      <circle cx="29" cy="25" r="2.5" />
      <circle cx="35" cy="16" r="2.5" />
      <circle cx="43" cy="16" r="2.5" />
    </svg>
  );
}

function ArrowIcon() {
  return (
    <svg viewBox="0 0 24 24" focusable="false" aria-hidden="true">
      <path d="M5 12h14M14 6l6 6-6 6" />
    </svg>
  );
}
