import { DATA_CURVE } from "../data/mockData";
import { Reveal } from "./ui";

/**
 * Veri-kalite eğrisi: üretken artırım hangi örnek sayısından sonra fayda verir?
 *
 * Ölçüm zinciri: nadir sınıfın (faz dengesizliği) sentetik verisi aşağı-akışta
 * 0,464 aldı — şansın altında. Nedeni o sınıfta yalnızca 12 gerçek örnek
 * olmasıydı. Örnek sayısı 12'den 132'ye çıkarılıp her noktada VAE yeniden
 * eğitildi; eşiğin ~48 örnek olduğu görüldü.
 */
export default function DataCurve() {
  const { points, threshold, threshold_n, baseRare, currentRare } = DATA_CURVE;
  if (!points.length) return null;

  // "mevcut" işareti eğitimdeki GERÇEK örnek sayısına konur. Nadir sınıf
  // takviye edildiğinde (--extra-rare) bu sayı taban değerden farklıdır;
  // sabit 12 yazmak eski konfigürasyonu gösteriyordu.
  const marked = currentRare
    ? points.reduce((a, p) =>
        Math.abs(p.n - currentRare) < Math.abs(a.n - currentRare) ? p : a).n
    : baseRare;

  const max = Math.max(...points.map((p) => p.value), threshold) * 1.1;

  return (
    <Reveal className="panel mt-6 p-6">
      <div className="mb-1 flex flex-wrap items-baseline justify-between gap-2">
        <h3 className="font-['Manrope'] text-lg font-bold text-ink">
          Üretken artırım ne zaman işe yarar?
        </h3>
        <span className="label-caps !text-[10px] text-muted">
          faz dengesizliği · 3 tohum · eşik {threshold.toFixed(2).replace(".", ",")}
        </span>
      </div>
      <p className="mb-5 max-w-3xl text-[12.5px] leading-relaxed text-muted">
        Nadir sınıfın sentetik verisi şansın altında kaldı. Nedenini ölçtük: o sınıfta
        yalnızca <b className="text-ink">{baseRare ?? 12} gerçek örnek</b> vardı. Örnek
        sayısını değiştirip eğriyi çıkardık — üretken modelin de bir taban veriye
        ihtiyacı var.
        {currentRare && baseRare && currentRare > baseRare && (
          <>
            {" "}
            Bulgu uygulandı: eğitim artık{" "}
            <b className="text-ink">{currentRare} gerçek örnekle</b> çalışıyor, yani
            eşiğin üstünde.
          </>
        )}
      </p>

      <div className="flex flex-col gap-2.5">
        {points.map((p) => {
          const pct = (p.value / max) * 100;
          const isThreshold = p.n === threshold_n;
          return (
            <div key={p.n} className="grid grid-cols-[92px_minmax(0,1fr)_86px] items-center gap-3">
              <span
                className={`text-[12px] ${isThreshold ? "font-semibold text-ink" : "text-muted"}`}
              >
                {p.n} örnek
                {p.n === marked && (
                  <span className="ml-1 text-[10px] text-muted">(mevcut)</span>
                )}
              </span>

              <div className="relative h-2.5 overflow-hidden rounded-full bg-bg2">
                <div
                  className={`h-full rounded-full transition-[width] duration-700 ${
                    p.passes ? "bg-ok" : "bg-crit"
                  }`}
                  style={{ width: `${pct}%` }}
                />
                {/* eşik çizgisi */}
                <div
                  className="absolute inset-y-0 w-px bg-warn/70"
                  style={{ left: `${(threshold / max) * 100}%` }}
                  aria-hidden
                />
              </div>

              <span
                className={`text-right font-mono text-[11.5px] ${
                  p.passes ? "text-ok" : "text-crit"
                }`}
              >
                {p.value.toFixed(3).replace(".", ",")}
                <span className="ml-1 text-[9.5px] text-muted">
                  ±{p.std.toFixed(3).replace(".", ",")}
                </span>
              </span>
            </div>
          );
        })}
      </div>

      <div className="mt-4 flex flex-wrap gap-4 border-t border-edge pt-3 text-[10px] uppercase tracking-[0.1em] text-muted">
        <span className="flex items-center gap-1.5">
          <i className="inline-block h-[3px] w-3.5 rounded bg-ok" />
          eşiği geçen
        </span>
        <span className="flex items-center gap-1.5">
          <i className="inline-block h-[3px] w-3.5 rounded bg-crit" />
          şans seviyesinde — fayda yok
        </span>
        <span className="flex items-center gap-1.5">
          <i className="inline-block h-3 w-px bg-warn/70" />
          kabul eşiği
        </span>
      </div>

      {threshold_n && (
        <p className="mt-4 rounded-xl border-l-2 border-primary bg-bg2/50 px-4 py-3 text-[12.5px] leading-relaxed text-muted">
          <b className="text-ink">Uygulanabilir kural.</b> Üretken artırımın fayda
          vermeye başladığı eşik{" "}
          <b className="text-ink">sınıf başına ~{threshold_n} gerçek örnek</b>. Bunun
          altında üretilen veri aşağı-akışta şansın çevresinde kalır — yani FaultVerse'in
          kapatması beklenen açığı kapatabilmesi için kendisinin de bir taban veriye
          ihtiyacı var.
        </p>
      )}
    </Reveal>
  );
}
