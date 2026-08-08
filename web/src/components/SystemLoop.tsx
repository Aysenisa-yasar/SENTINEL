import { useEffect, useRef } from "react";

const LOOP_STEPS = [
  {
    no: "01",
    phase: "Simülasyon",
    title: "Şebekenin olasılık alanını kurar.",
    body: "Topoloji, yük profili ve arıza koşulları birlikte değiştirilir; nadir olaylar kontrollü biçimde görünür hâle gelir.",
    input: "Topoloji + yük + arıza koşulları",
    output: "Kontrollü senaryolar",
    tone: "loop-tone-cyan",
  },
  {
    no: "02",
    phase: "FaultVerse",
    title: "Gerçeği beklemek yerine öğretir.",
    body: "Sentetik vakalar ortak bir veri dilinde birleşir. Her örnek; zamanı, arıza tipini ve topolojik bağlamını korur.",
    input: "Ham simülasyon izleri",
    output: "Etiketli veri evreni",
    tone: "loop-tone-mint",
  },
  {
    no: "03",
    phase: "Kalite filtresi",
    title: "Fizik dışını veri olmadan önce durdurur.",
    body: "Tutarlılık kontrolleri, dengesiz sınıflar ve güvenilmez örnekler eğitim hattına ulaşmadan ayıklanır.",
    input: "Aday veri havuzu",
    output: "Güvenilir eğitim seti",
    tone: "loop-tone-amber",
  },
  {
    no: "04",
    phase: "TopoFault",
    title: "Sinyali, şebekenin yapısı içinde düşünür.",
    body: "Zamansal değişim ve topolojik komşuluk aynı modelde buluşur; arıza yalnız sınıflandırılmaz, ağ üzerinde izlenir.",
    input: "Zaman serisi + şebeke grafı",
    output: "Arıza türü + aday düğümler",
    tone: "loop-tone-violet",
  },
  {
    no: "05",
    phase: "Belirsizlik / konum",
    title: "Sadece neresi değil, ne kadar emin olduğunu söyler.",
    body: "Tek bir kesin cevap yerine sıralı konum adayları ve güven düzeyi üretilir; operatör kararın sınırlarını görür.",
    input: "Model olasılıkları",
    output: "Konum + güven bandı",
    tone: "loop-tone-coral",
  },
  {
    no: "06",
    phase: "Geri besleme",
    title: "Her sonuç, bir sonraki soruyu daha akıllı kurar.",
    body: "Zayıf güvenli ve zor vakalar yeniden simülasyona taşınır. Sistem eksik olduğu bölgeleri bizzat yeni veriye dönüştürür.",
    input: "Hata + belirsizlik sinyali",
    output: "Daha zor yeni senaryolar",
    tone: "loop-tone-blue",
  },
] as const;

/** Yörünge üzerindeki faz düğümleri (lemniskat yolu üzerinde el ile yerleştirilmiş). */
const ORBIT_NODES = [
  { x: 205, y: 84, accent: "#47d7ff", label: "01" },
  { x: 142, y: 150, accent: "#6fffd2", label: "02" },
  { x: 205, y: 216, accent: "#ffbf69", label: "03" },
  { x: 400, y: 84, accent: "#a997ff", label: "04" },
  { x: 458, y: 150, accent: "#ff786c", label: "05" },
  { x: 400, y: 216, accent: "#7ba9ff", label: "06" },
] as const;

const GRAIN =
  "url(\"data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='180' height='180'%3E%3Cfilter id='n'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='0.9' numOctaves='2' stitchTiles='stitch'/%3E%3CfeColorMatrix type='saturate' values='0'/%3E%3CfeComponentTransfer%3E%3CfeFuncA type='linear' slope='0.055'/%3E%3C/feComponentTransfer%3E%3C/filter%3E%3Crect width='100%25' height='100%25' filter='url(%23n)'/%3E%3C/svg%3E\")";

export default function SystemLoop() {
  const sectionRef = useRef<HTMLElement>(null);
  const scrollRef = useRef<HTMLDivElement>(null);
  const fillRef = useRef<HTMLSpanElement>(null);
  const countRef = useRef<HTMLSpanElement>(null);

  /* Görünüme girince sinematik açılış */
  useEffect(() => {
    const root = sectionRef.current;
    if (!root) return;
    const io = new IntersectionObserver(
      (entries) =>
        entries.forEach((e) => {
          if (e.isIntersecting) {
            e.target.classList.add("is-in");
            io.unobserve(e.target);
          }
        }),
      { threshold: 0.18, rootMargin: "0px 0px -40px 0px" },
    );
    root.querySelectorAll("[data-reveal]").forEach((n) => io.observe(n));
    return () => io.disconnect();
  }, []);

  /* Yatay akış: ilerleme çubuğu + aktif kart (re-render yok, doğrudan DOM) */
  useEffect(() => {
    const el = scrollRef.current;
    if (!el) return;
    let raf = 0;
    let lastCurrent = -1;
    const steps = Array.from(el.querySelectorAll<HTMLElement>(".loop-step"));
    const onScroll = () => {
      cancelAnimationFrame(raf);
      raf = requestAnimationFrame(() => {
        const max = el.scrollWidth - el.clientWidth;
        const p = max > 0 ? el.scrollLeft / max : 0;
        if (fillRef.current) fillRef.current.style.transform = `scaleX(${p})`;
        const cur = Math.min(steps.length - 1, Math.round(p * (steps.length - 1)));
        if (cur !== lastCurrent) {
          lastCurrent = cur;
          steps.forEach((s, i) => s.classList.toggle("is-current", i === cur));
          if (countRef.current) countRef.current.textContent = String(cur + 1).padStart(2, "0");
        }
      });
    };
    el.addEventListener("scroll", onScroll, { passive: true });
    onScroll();
    return () => {
      el.removeEventListener("scroll", onScroll);
      cancelAnimationFrame(raf);
    };
  }, []);

  /* Masaüstünde sürükleyerek kaydırma */
  useEffect(() => {
    const el = scrollRef.current;
    if (!el) return;
    let down = false;
    let startX = 0;
    let startLeft = 0;
    const onDown = (e: PointerEvent) => {
      if (e.pointerType !== "mouse") return;
      down = true;
      startX = e.clientX;
      startLeft = el.scrollLeft;
      el.classList.add("is-dragging");
    };
    const onMove = (e: PointerEvent) => {
      if (!down) return;
      el.scrollLeft = startLeft - (e.clientX - startX);
    };
    const onUp = () => {
      down = false;
      el.classList.remove("is-dragging");
    };
    el.addEventListener("pointerdown", onDown);
    window.addEventListener("pointermove", onMove);
    window.addEventListener("pointerup", onUp);
    return () => {
      el.removeEventListener("pointerdown", onDown);
      window.removeEventListener("pointermove", onMove);
      window.removeEventListener("pointerup", onUp);
    };
  }, []);

  return (
    <section id="mimari" ref={sectionRef} className="loop-section" aria-labelledby="loop-title">
      <style>{`
        .loop-section {
          --loop-bg: #02050b;
          --loop-ink: #ecf8ff;
          --loop-muted: #8199a8;
          position: relative;
          isolation: isolate;
          overflow: hidden;
          padding: clamp(7rem, 12vw, 12rem) 0 clamp(6rem, 10vw, 10rem);
          color: var(--loop-ink);
          background:
            radial-gradient(120% 92% at 50% 50%, transparent 58%, rgba(0, 0, 0, 0.42) 100%),
            radial-gradient(70rem 44rem at 50% 43%, rgba(71, 215, 255, 0.075), transparent 68%),
            linear-gradient(180deg, rgba(2, 5, 11, 0.98), rgba(3, 10, 19, 0.92) 54%, rgba(2, 5, 11, 0.98));
        }

        .loop-section::before {
          content: "";
          position: absolute;
          z-index: -1;
          inset: 0;
          opacity: 0.2;
          background-image:
            linear-gradient(rgba(128, 221, 255, 0.08) 1px, transparent 1px),
            linear-gradient(90deg, rgba(128, 221, 255, 0.08) 1px, transparent 1px);
          background-size: 5.5rem 5.5rem;
          mask-image: radial-gradient(ellipse 64% 68% at 50% 45%, #000, transparent 82%);
        }

        /* film greni + gezen ışık kütleleri */
        .loop-grain {
          position: absolute;
          z-index: -1;
          inset: 0;
          pointer-events: none;
          background-image: ${GRAIN};
          background-size: 180px 180px;
        }

        .loop-aura {
          position: absolute;
          z-index: -1;
          width: 46rem;
          height: 46rem;
          border-radius: 50%;
          pointer-events: none;
          filter: blur(90px);
          opacity: 0.5;
        }

        .loop-aura-a {
          top: -14rem;
          left: -12rem;
          background: radial-gradient(circle, rgba(71, 215, 255, 0.14), transparent 65%);
          animation: loop-aura-drift 26s ease-in-out infinite;
        }

        .loop-aura-b {
          right: -14rem;
          bottom: -16rem;
          background: radial-gradient(circle, rgba(111, 255, 210, 0.11), transparent 65%);
          animation: loop-aura-drift 32s ease-in-out -12s infinite reverse;
        }

        @keyframes loop-aura-drift {
          0%, 100% { transform: translate3d(0, 0, 0) scale(1); }
          50% { transform: translate3d(6rem, 3rem, 0) scale(1.12); }
        }

        .loop-shell {
          width: min(100%, 100rem);
          margin-inline: auto;
        }

        .loop-intro {
          display: grid;
          grid-template-columns: minmax(0, 1.5fr) minmax(17rem, 0.5fr);
          gap: clamp(3rem, 8vw, 9rem);
          align-items: end;
          padding-inline: clamp(1.25rem, 4.5vw, 4.5rem);
        }

        .loop-kicker,
        .loop-core-label,
        .loop-step-phase,
        .loop-data-label,
        .loop-scroll-hint,
        .loop-progress-count,
        .loop-return-label {
          margin: 0;
          font-family: "IBM Plex Mono", ui-monospace, SFMono-Regular, Menlo, monospace;
          font-size: 0.64rem;
          font-weight: 600;
          letter-spacing: 0.2em;
          line-height: 1.5;
          text-transform: uppercase;
        }

        .loop-kicker {
          display: flex;
          align-items: center;
          gap: 0.8rem;
          color: #6fffd2;
        }

        .loop-kicker::before {
          content: "";
          width: 2.5rem;
          height: 1px;
          background: currentColor;
          box-shadow: 0 0 1.2rem currentColor;
        }

        .loop-title {
          max-width: 11ch;
          margin: 1.6rem 0 0;
          font-family: "Manrope", Inter, ui-sans-serif, system-ui, sans-serif;
          font-size: clamp(3.2rem, 7.25vw, 7.8rem);
          font-weight: 740;
          letter-spacing: -0.075em;
          line-height: 0.91;
          text-wrap: balance;
        }

        .loop-title-emphasis {
          color: transparent;
          background: linear-gradient(105deg, #ecf8ff 0%, #73ddff 34%, #6fffd2 52%, #73ddff 70%, #ecf8ff 100%);
          background-size: 230% 100%;
          background-clip: text;
          -webkit-background-clip: text;
          filter: drop-shadow(0 0 2rem rgba(71, 215, 255, 0.12));
          animation: loop-shimmer 8s ease-in-out infinite;
        }

        @keyframes loop-shimmer {
          0%, 100% { background-position: 0% 0; }
          50% { background-position: 100% 0; }
        }

        .loop-intro-copy {
          margin: 0 0 0.45rem;
          color: #9ab1bd;
          font-size: clamp(0.96rem, 1.25vw, 1.15rem);
          line-height: 1.75;
          text-wrap: pretty;
        }

        /* ---- yörünge: lemniskat + akan ışık ---- */
        .loop-orbit {
          position: relative;
          width: min(92vw, 42rem);
          margin: clamp(4rem, 7vw, 7rem) auto clamp(3rem, 5vw, 5rem);
        }

        .loop-orbit-svg {
          display: block;
          width: 100%;
          height: auto;
          overflow: visible;
        }

        .loop-orbit-path {
          filter: drop-shadow(0 0 0.6rem rgba(71, 215, 255, 0.35));
        }

        .loop-orbit-dash {
          stroke-dasharray: 2 11;
          animation: loop-dash-drift 7s linear infinite;
        }

        @keyframes loop-dash-drift {
          to { stroke-dashoffset: -52; }
        }

        .loop-comet {
          fill: #d9f6ff;
          filter: drop-shadow(0 0 6px rgba(71, 215, 255, 0.95)) drop-shadow(0 0 16px rgba(71, 215, 255, 0.5));
        }

        .loop-comet-b {
          fill: #baffe9;
          filter: drop-shadow(0 0 5px rgba(111, 255, 210, 0.95)) drop-shadow(0 0 14px rgba(111, 255, 210, 0.45));
        }

        .loop-node circle {
          animation: loop-node-pulse 10s ease-in-out infinite;
          animation-delay: calc(var(--i) * 1.66s);
          filter: drop-shadow(0 0 6px currentColor);
        }

        .loop-node text {
          fill: #7d95a4;
          font-family: "IBM Plex Mono", ui-monospace, monospace;
          font-size: 9px;
          letter-spacing: 0.14em;
        }

        @keyframes loop-node-pulse {
          0%, 14%, 100% { opacity: 0.5; }
          6% { opacity: 1; }
        }

        .loop-core-content {
          position: absolute;
          inset: 0;
          z-index: 1;
          display: grid;
          place-content: center;
          text-align: center;
          padding: 1.5rem;
          pointer-events: none;
          background: radial-gradient(ellipse 42% 34% at 50% 50%, rgba(2, 5, 11, 0.92), transparent 74%);
        }

        .loop-core-label {
          color: #6fffd2;
        }

        .loop-core-title {
          display: block;
          margin-top: 0.45rem;
          font-family: "Manrope", Inter, ui-sans-serif, system-ui, sans-serif;
          font-size: clamp(1rem, 2vw, 1.5rem);
          font-weight: 700;
          letter-spacing: -0.035em;
        }

        .loop-flow-head {
          display: flex;
          align-items: end;
          justify-content: space-between;
          gap: 2rem;
          padding: 0 clamp(1.25rem, 4.5vw, 4.5rem) 1.25rem;
        }

        .loop-flow-title {
          margin: 0;
          font-family: "Manrope", Inter, ui-sans-serif, system-ui, sans-serif;
          font-size: clamp(1.25rem, 2.2vw, 2rem);
          font-weight: 650;
          letter-spacing: -0.035em;
        }

        .loop-scroll-hint {
          flex: none;
          color: #68808e;
          animation: loop-hint-nudge 2.6s ease-in-out infinite;
        }

        @keyframes loop-hint-nudge {
          0%, 100% { transform: translateX(0); opacity: 0.75; }
          50% { transform: translateX(0.4rem); opacity: 1; }
        }

        .loop-scroll {
          overflow-x: auto;
          overscroll-behavior-inline: contain;
          scroll-snap-type: inline mandatory;
          scrollbar-width: none;
          cursor: grab;
        }

        .loop-scroll::-webkit-scrollbar { display: none; }

        .loop-scroll.is-dragging {
          cursor: grabbing;
          user-select: none;
          scroll-snap-type: none;
        }

        .loop-scroll:focus-visible {
          outline: 1px solid rgba(185, 240, 255, 0.72);
          outline-offset: -1px;
        }

        .loop-track {
          display: flex;
          width: max-content;
          min-width: 100%;
          margin: 0;
          padding: 0 clamp(1.25rem, 4.5vw, 4.5rem);
          list-style: none;
          border-block: 1px solid rgba(128, 221, 255, 0.14);
        }

        .loop-step {
          --loop-accent: #47d7ff;
          position: relative;
          display: flex;
          flex: 0 0 clamp(20rem, 34vw, 33rem);
          min-height: clamp(31rem, 48vw, 38rem);
          flex-direction: column;
          padding: clamp(1.7rem, 3vw, 3rem) clamp(1.5rem, 3vw, 3.4rem) clamp(1.9rem, 3vw, 3rem);
          scroll-snap-align: start;
          overflow: hidden;
          background: linear-gradient(180deg, color-mix(in srgb, var(--loop-accent) 4%, transparent), transparent 42%);
          transition:
            background 300ms ease,
            opacity 950ms cubic-bezier(0.2, 0.7, 0.2, 1),
            transform 950ms cubic-bezier(0.2, 0.7, 0.2, 1),
            filter 950ms cubic-bezier(0.2, 0.7, 0.2, 1);
        }

        .loop-step + .loop-step {
          border-left: 1px solid rgba(128, 221, 255, 0.14);
        }

        .loop-step:hover,
        .loop-step.is-current {
          background: linear-gradient(180deg, color-mix(in srgb, var(--loop-accent) 10%, transparent), transparent 56%);
        }

        /* kart üzerinde süpürülen ışık */
        .loop-step::after {
          content: "";
          position: absolute;
          inset: 0;
          pointer-events: none;
          background: linear-gradient(115deg, transparent 32%, rgba(236, 248, 255, 0.055) 46%, transparent 60%);
          transform: translateX(-130%);
          transition: transform 900ms ease;
        }

        .loop-step:hover::after {
          transform: translateX(130%);
        }

        .loop-tone-cyan { --loop-accent: #47d7ff; }
        .loop-tone-mint { --loop-accent: #6fffd2; }
        .loop-tone-amber { --loop-accent: #ffbf69; }
        .loop-tone-violet { --loop-accent: #a997ff; }
        .loop-tone-coral { --loop-accent: #ff786c; }
        .loop-tone-blue { --loop-accent: #7ba9ff; }

        .loop-step-top {
          display: flex;
          align-items: flex-start;
          justify-content: space-between;
          gap: 1rem;
        }

        .loop-step-number {
          color: color-mix(in srgb, var(--loop-accent) 72%, white);
          font-family: "Manrope", Inter, ui-sans-serif, system-ui, sans-serif;
          font-size: clamp(5.6rem, 9vw, 8.8rem);
          font-weight: 300;
          letter-spacing: -0.09em;
          line-height: 0.73;
          opacity: 0.82;
          text-shadow: 0 0 2.8rem color-mix(in srgb, var(--loop-accent) 18%, transparent);
          transition: opacity 300ms ease, transform 300ms ease;
        }

        .loop-step:hover .loop-step-number,
        .loop-step.is-current .loop-step-number {
          opacity: 1;
          transform: translateY(-0.2rem);
        }

        .loop-step-phase {
          max-width: 9rem;
          padding-top: 0.25rem;
          color: var(--loop-accent);
          text-align: right;
        }

        .loop-step-title {
          max-width: 12ch;
          margin: clamp(3.5rem, 6vw, 5.5rem) 0 0;
          font-family: "Manrope", Inter, ui-sans-serif, system-ui, sans-serif;
          font-size: clamp(1.75rem, 3vw, 2.75rem);
          font-weight: 650;
          letter-spacing: -0.055em;
          line-height: 1.04;
          text-wrap: balance;
        }

        .loop-step-body {
          max-width: 31rem;
          margin: 1.4rem 0 0;
          color: #8ea5b2;
          font-size: clamp(0.88rem, 1.1vw, 1rem);
          line-height: 1.72;
          text-wrap: pretty;
        }

        .loop-data {
          display: grid;
          grid-template-columns: 1fr auto 1fr;
          gap: 1rem;
          align-items: center;
          margin-top: auto;
          padding-top: 2rem;
          border-top: 1px solid rgba(128, 221, 255, 0.12);
        }

        .loop-data-block:last-child {
          text-align: right;
        }

        .loop-data-label {
          display: block;
          margin-bottom: 0.4rem;
          color: #5f7785;
          font-size: 0.55rem;
        }

        .loop-data-value {
          display: block;
          color: #b7cad3;
          font-size: 0.72rem;
          line-height: 1.45;
        }

        .loop-data-arrow {
          color: var(--loop-accent);
          font-size: 1.35rem;
          text-shadow: 0 0 1rem var(--loop-accent);
        }

        /* ---- akış ilerlemesi ---- */
        .loop-progress {
          display: flex;
          align-items: center;
          gap: 1.1rem;
          margin-top: 1.15rem;
          padding-inline: clamp(1.25rem, 4.5vw, 4.5rem);
        }

        .loop-progress-track {
          position: relative;
          flex: 1;
          height: 2px;
          overflow: hidden;
          border-radius: 999px;
          background: rgba(128, 221, 255, 0.14);
        }

        .loop-progress-fill {
          position: absolute;
          inset: 0;
          transform: scaleX(0);
          transform-origin: left center;
          border-radius: inherit;
          background: linear-gradient(90deg, #47d7ff, #6fffd2);
          box-shadow: 0 0 0.9rem rgba(71, 215, 255, 0.55);
          transition: transform 140ms linear;
        }

        .loop-progress-count {
          flex: none;
          color: #9ab1bd;
        }

        .loop-progress-count em {
          font-style: normal;
          color: #6fffd2;
        }

        /* ---- döngü kapanışı ---- */
        .loop-return {
          position: relative;
          display: grid;
          grid-template-columns: auto minmax(0, 1fr) auto;
          gap: clamp(1rem, 3vw, 3rem);
          align-items: center;
          margin: clamp(2rem, 4vw, 4rem) clamp(1.25rem, 4.5vw, 4.5rem) 0;
          padding-top: clamp(1.5rem, 3vw, 2.5rem);
        }

        .loop-return::before {
          content: "";
          position: absolute;
          top: 0;
          right: 0;
          left: 0;
          height: 1px;
          background-image:
            repeating-linear-gradient(90deg, transparent 0 10px, rgba(236, 248, 255, 0.9) 10px 13px, transparent 13px 24px),
            linear-gradient(90deg, #7ba9ff, #6fffd2 48%, #47d7ff);
          box-shadow: 0 0 1.5rem rgba(71, 215, 255, 0.25);
          animation: loop-flow-back 1.4s linear infinite;
        }

        @keyframes loop-flow-back {
          to { background-position: -24px 0, 0 0; }
        }

        .loop-return-marker {
          display: grid;
          width: 2.6rem;
          height: 2.6rem;
          place-items: center;
          border: 1px solid rgba(111, 255, 210, 0.38);
          border-radius: 50%;
          color: #6fffd2;
          font-size: 1.25rem;
          box-shadow: inset 0 0 1.4rem rgba(111, 255, 210, 0.08), 0 0 1.5rem rgba(111, 255, 210, 0.08);
          animation: loop-marker-pulse 3.2s ease-in-out infinite;
        }

        @keyframes loop-marker-pulse {
          0%, 100% { box-shadow: inset 0 0 1.4rem rgba(111, 255, 210, 0.08), 0 0 1rem rgba(111, 255, 210, 0.08); }
          50% { box-shadow: inset 0 0 1.4rem rgba(111, 255, 210, 0.14), 0 0 2.2rem rgba(111, 255, 210, 0.22); }
        }

        .loop-return-label {
          color: #6fffd2;
        }

        .loop-return-copy {
          margin: 0.35rem 0 0;
          color: #b7cad3;
          font-size: clamp(0.82rem, 1.1vw, 1rem);
          line-height: 1.55;
        }

        .loop-return-route {
          color: #718896;
          font-family: "IBM Plex Mono", ui-monospace, monospace;
          font-size: 0.65rem;
          letter-spacing: 0.13em;
          text-transform: uppercase;
          white-space: nowrap;
        }

        /* ---- sinematik giriş ---- */
        [data-reveal] {
          opacity: 0;
          transform: translateY(26px);
          filter: blur(10px);
          transition:
            opacity 950ms cubic-bezier(0.2, 0.7, 0.2, 1),
            transform 950ms cubic-bezier(0.2, 0.7, 0.2, 1),
            filter 950ms cubic-bezier(0.2, 0.7, 0.2, 1);
        }

        [data-reveal].is-in {
          opacity: 1;
          transform: none;
          filter: none;
        }

        .loop-step[data-reveal] {
          opacity: 0;
          transform: translateY(34px);
          filter: blur(10px);
        }

        .loop-step[data-reveal].is-in {
          opacity: 1;
          transform: none;
          filter: none;
        }

        @media (max-width: 760px) {
          .loop-intro {
            grid-template-columns: 1fr;
            gap: 1.8rem;
          }

          .loop-title {
            max-width: 10ch;
          }

          .loop-intro-copy {
            max-width: 32rem;
          }

          .loop-flow-head {
            align-items: center;
          }

          .loop-scroll-hint {
            max-width: 7rem;
            text-align: right;
          }

          .loop-step {
            flex-basis: min(86vw, 25rem);
            min-height: 33rem;
          }

          .loop-return {
            grid-template-columns: auto 1fr;
          }

          .loop-return-route {
            grid-column: 2;
            white-space: normal;
          }
        }

        @media (prefers-reduced-motion: reduce) {
          .loop-aura-a,
          .loop-aura-b,
          .loop-orbit-dash,
          .loop-title-emphasis,
          .loop-scroll-hint,
          .loop-return::before,
          .loop-return-marker,
          .loop-node circle {
            animation: none;
          }

          .loop-comet,
          .loop-comet-b {
            display: none;
          }

          .loop-step,
          .loop-step-number,
          .loop-step::after {
            transition: none;
          }

          [data-reveal],
          .loop-step[data-reveal] {
            opacity: 1;
            transform: none;
            filter: none;
            transition: none;
          }
        }
      `}</style>

      <div className="loop-grain" aria-hidden="true" />
      <div className="loop-aura loop-aura-a" aria-hidden="true" />
      <div className="loop-aura loop-aura-b" aria-hidden="true" />

      <div className="loop-shell">
        <header className="loop-intro">
          <div>
            <p className="loop-kicker" data-reveal>04 / Sistem mimarisi</p>
            <h2 id="loop-title" className="loop-title" data-reveal style={{ transitionDelay: "90ms" }}>
              Bir boru hattı değil. <span className="loop-title-emphasis">Öğrenen bir döngü.</span>
            </h2>
          </div>
          <p className="loop-intro-copy" data-reveal style={{ transitionDelay: "200ms" }}>
            SENTINEL’de veri üretimi, teşhis ve belirsizlik birbirinden kopuk modüller değildir.
            Her çıktı bir sonraki simülasyonu şekillendirir; sistem kör noktalarını sürekli yeni
            öğrenme malzemesine çevirir.
          </p>
        </header>

        <div className="loop-orbit" data-reveal aria-label="Kapalı öğrenme döngüsü">
          <svg viewBox="0 0 600 300" className="loop-orbit-svg" aria-hidden="true">
            <defs>
              <linearGradient id="loopStroke" x1="0" y1="0" x2="1" y2="0">
                <stop offset="0" stopColor="#7ba9ff" stopOpacity="0.55" />
                <stop offset="0.5" stopColor="#47d7ff" stopOpacity="0.85" />
                <stop offset="1" stopColor="#6fffd2" stopOpacity="0.55" />
              </linearGradient>
            </defs>
            <path
              id="loopPath"
              className="loop-orbit-path"
              d="M300,150 C258,62 142,62 142,150 C142,238 258,238 300,150 C342,62 458,62 458,150 C458,238 342,238 300,150"
              fill="none"
              stroke="url(#loopStroke)"
              strokeWidth="1.2"
            />
            <path
              className="loop-orbit-dash"
              d="M300,150 C258,62 142,62 142,150 C142,238 258,238 300,150 C342,62 458,62 458,150 C458,238 342,238 300,150"
              fill="none"
              stroke="rgba(128,221,255,0.5)"
              strokeWidth="1"
            />
            {ORBIT_NODES.map((n, i) => (
              <g key={n.label} className="loop-node" style={{ ["--i" as string]: i, color: n.accent }}>
                <circle cx={n.x} cy={n.y} r="4" fill={n.accent} />
                <text x={n.x} y={n.y < 150 ? n.y - 14 : n.y + 22} textAnchor="middle">
                  {n.label}
                </text>
              </g>
            ))}
            <circle r="3.2" className="loop-comet">
              <animateMotion dur="10s" repeatCount="indefinite">
                <mpath href="#loopPath" />
              </animateMotion>
            </circle>
            <circle r="2.2" className="loop-comet loop-comet-b">
              <animateMotion dur="10s" begin="-5s" repeatCount="indefinite">
                <mpath href="#loopPath" />
              </animateMotion>
            </circle>
          </svg>
          <div className="loop-core-content">
            <span className="loop-core-label">Closed intelligence circuit</span>
            <strong className="loop-core-title">Her tahmin, sisteme geri döner.</strong>
          </div>
        </div>

        <div className="loop-flow-head" data-reveal>
          <h3 className="loop-flow-title">Tek olay. Altı kesintisiz hareket.</h3>
          <span className="loop-scroll-hint">Yatay keşfet&nbsp; →</span>
        </div>

        <div
          ref={scrollRef}
          className="loop-scroll"
          role="region"
          aria-label="SENTINEL kapalı döngü sistem akışı"
          tabIndex={0}
        >
          <ol className="loop-track">
            {LOOP_STEPS.map((step, i) => (
              <li
                key={step.no}
                className={`loop-step ${step.tone}`}
                data-reveal
                style={{ transitionDelay: `${i * 90}ms` }}
              >
                <div className="loop-step-top">
                  <span className="loop-step-number" aria-hidden="true">{step.no}</span>
                  <span className="loop-step-phase">{step.phase}</span>
                </div>

                <h4 className="loop-step-title">{step.title}</h4>
                <p className="loop-step-body">{step.body}</p>

                <div className="loop-data" aria-label={`${step.input} girdisinden ${step.output} çıktısına`}>
                  <span className="loop-data-block">
                    <span className="loop-data-label">Girdi</span>
                    <span className="loop-data-value">{step.input}</span>
                  </span>
                  <span className="loop-data-arrow" aria-hidden="true">→</span>
                  <span className="loop-data-block">
                    <span className="loop-data-label">Çıktı</span>
                    <span className="loop-data-value">{step.output}</span>
                  </span>
                </div>
              </li>
            ))}
          </ol>
        </div>

        <div className="loop-progress" aria-hidden="true">
          <div className="loop-progress-track">
            <span ref={fillRef} className="loop-progress-fill" />
          </div>
          <span className="loop-progress-count">
            <em ref={countRef}>01</em>&nbsp;/&nbsp;06
          </span>
        </div>

        <div className="loop-return" data-reveal>
          <span className="loop-return-marker" aria-hidden="true">↺</span>
          <div>
            <span className="loop-return-label">Döngü kapanır</span>
            <p className="loop-return-copy">
              Belirsizliğin yüksek olduğu bölgeler, yeni sentetik vakaların öncelik haritasına dönüşür.
            </p>
          </div>
          <span className="loop-return-route">06&nbsp; Geri besleme &nbsp;→&nbsp; 01&nbsp; Simülasyon</span>
        </div>
      </div>
    </section>
  );
}
