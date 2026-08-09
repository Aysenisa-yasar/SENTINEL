import { useEffect, useState } from "react";

/**
 * Rapor talebi kartı — onaylı gönderim akışının ziyaretçi tarafı.
 *
 * Ziyaretçi e-postasını girer; rapor DOĞRUDAN gitmez. Önce yöneticiye tek
 * kullanımlık onay bağlantısı gider, yönetici onaylarsa rapor talep edene
 * ulaşır. Böylece herkes talep edebilir ama kimin rapor alacağına yönetici
 * karar verir.
 *
 * Gönderimi sahada çalışan servis yapar (scripts/api_server.py); statik site
 * e-posta gönderemez. Servis yoksa kart kendini kapatır ve tanıtım sitesi
 * sorunsuz açılmaya devam eder.
 */
type Health = { ok: boolean; mail_configured: boolean; dry_run: boolean };
type Phase =
  | "checking"
  | "waking"    // bulut konteyneri uyanıyor — henüz "çevrimdışı" değil
  | "offline"
  | "ready"
  | "sending"
  | "pending"
  | "error";

const API =
  (import.meta as unknown as { env?: Record<string, string> }).env
    ?.VITE_SENTINEL_API ?? "http://127.0.0.1:8600";

export default function ReportButton() {
  const [phase, setPhase] = useState<Phase>("checking");
  const [health, setHealth] = useState<Health | null>(null);
  const [email, setEmail] = useState("");
  const [name, setName] = useState("");
  const [message, setMessage] = useState("");

  useEffect(() => {
    let alive = true;
    let controller = new AbortController();
    let timer = 0;

    /**
     * Ücretsiz bulut katmanları (Render vb.) işlemsiz kalan servisi uyutur.
     * Render'ın kendi uyarısı: uyanma isteği "50 saniye veya daha fazla"
     * geciktirebiliyor — bu, konteynerin ayağa kalkma süresidir; servisin
     * kendisi (hafif mod) bir saniyede açılır.
     *
     * Bu yüzden tek kısa deneme yetmez: eski 2,5 sn'lik yoklama uyuyan
     * serviste DAİMA başarısız oluyordu ve siteye ilk giren kişi kartı hep
     * "çevrimdışı" görüyordu. Toplam ~60 saniyeye yayılan denemeler uyanmaya
     * zaman tanır. Bu sırada kart "uyanıyor" der; sessizce beklemez, çünkü
     * kullanıcı bir şeyin olduğunu görmeli.
     */
    const TIMEOUTS = [8000, 15000, 20000, 20000];
    const probe = (attempt: number) => {
      controller = new AbortController();
      timer = window.setTimeout(() => controller.abort(), TIMEOUTS[attempt]);
      fetch(`${API}/api/health`, { signal: controller.signal })
        .then((r) => (r.ok ? r.json() : Promise.reject(new Error(String(r.status)))))
        .then((h: Health) => {
          if (!alive) return;
          setHealth(h);
          setPhase("ready");
        })
        .catch(() => {
          if (!alive) return;
          if (attempt + 1 < TIMEOUTS.length) {
            setPhase("waking");
            window.setTimeout(() => alive && probe(attempt + 1), 1500);
          } else {
            setPhase("offline");
          }
        })
        .finally(() => window.clearTimeout(timer));
    };
    probe(0);

    return () => {
      alive = false;
      controller.abort();
      window.clearTimeout(timer);
    };
  }, []);

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    if (!email.trim()) return;
    setPhase("sending");
    setMessage("");
    try {
      const res = await fetch(`${API}/api/request-report`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ email: email.trim(), name: name.trim(), topology: "ieee33" }),
      });
      const data = await res.json();
      if (!res.ok || !data.ok) throw new Error(data.error || `HTTP ${res.status}`);
      setPhase("pending");
      setMessage(
        data.dry_run
          ? "Kuru çalışma: onay isteği üretildi, e-posta gönderilmedi."
          : "Talebiniz alındı. Yönetici onayladığında rapor bu adrese gelecek.",
      );
      setEmail("");
      setName("");
    } catch (err) {
      setPhase("error");
      setMessage(err instanceof Error ? err.message : "bilinmeyen hata");
    }
  }

  const busy = phase === "sending";
  const locked = phase === "checking" || phase === "waking" || phase === "offline";

  if (phase === "waking") {
    return (
      <div className="panel p-4">
        <div className="label-caps mb-2">Şebeke Durum Raporu</div>
        <p className="text-[11.5px] leading-relaxed text-muted">
          Rapor servisi uyanıyor… Ücretsiz sunucu işlemsiz kalınca uykuya geçiyor,
          ilk istek yaklaşık bir dakika sürebilir.
        </p>
      </div>
    );
  }

  if (phase === "offline") {
    return (
      <div className="panel p-4">
        <div className="label-caps mb-2">Şebeke Durum Raporu</div>
        <p className="text-[11.5px] leading-relaxed text-muted">
          Rapor servisi çalışmıyor. Sahada başlatmak için:
          <code className="mt-1.5 block rounded-lg border border-edge bg-bg2/60 px-2 py-1 font-mono text-[10.5px] text-ink">
            python scripts/api_server.py
          </code>
        </p>
      </div>
    );
  }

  return (
    <div className="panel p-4">
      <div className="label-caps mb-2">Şebeke Durum Raporu İste</div>
      <p className="mb-3 text-[11.5px] leading-relaxed text-muted">
        E-postanızı bırakın. Rapor doğrudan gönderilmez — önce yönetici onaylar,
        onay verilirse anlık teşhis raporu bu adrese ulaşır.
      </p>

      <form onSubmit={submit} className="flex flex-col gap-2">
        <input
          type="text"
          value={name}
          onChange={(e) => setName(e.target.value)}
          placeholder="Adınız (isteğe bağlı)"
          disabled={locked || busy}
          maxLength={80}
          className="w-full rounded-lg border border-edge bg-bg2/60 px-3 py-2 text-[12.5px] text-ink outline-none transition-colors placeholder:text-muted focus:border-primary/60 disabled:opacity-60"
        />
        <input
          type="email"
          required
          value={email}
          onChange={(e) => setEmail(e.target.value)}
          placeholder="e-posta@adresiniz.com"
          disabled={locked || busy}
          maxLength={254}
          className="w-full rounded-lg border border-edge bg-bg2/60 px-3 py-2 text-[12.5px] text-ink outline-none transition-colors placeholder:text-muted focus:border-primary/60 disabled:opacity-60"
        />
        <button
          type="submit"
          disabled={locked || busy || !email.trim()}
          aria-busy={busy}
          className="w-full rounded-xl border border-primary/50 bg-primary/10 px-4 py-2.5 text-[13px] font-semibold text-primary transition-colors hover:bg-primary/20 disabled:cursor-not-allowed disabled:opacity-60"
        >
          {busy ? "Gönderiliyor…" : "Rapor iste"}
        </button>
      </form>

      {message && (
        <p
          className={`mt-2.5 text-[11px] leading-relaxed ${
            phase === "error" ? "text-crit" : phase === "pending" ? "text-ok" : "text-muted"
          }`}
        >
          {phase === "pending" ? "✓ " : ""}
          {message}
        </p>
      )}

      {health && !health.mail_configured && (
        <p className="mt-2.5 text-[11px] leading-relaxed text-warn">
          E-posta ayarlanmamış — <code className="font-mono">.env</code> dosyasındaki
          SMTP bilgilerini doldurun.
        </p>
      )}
    </div>
  );
}
