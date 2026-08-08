"""Beş boyutlu sentetik veri kalite skoru (rapor Şekil 2).

Her boyut 0–1 aralığında; genel skor beşinin ortalamasıdır. Eşiği geçemeyen
üretimler döngüye alınmaz (veri kartına reddedildi olarak yazılır).

    1. İstatistiksel benzerlik — kanal bazında ortalama/std uzaklığı
    2. Spektral benzerlik      — FFT genlik spektrumu kosinüs benzerliği
    3. Fiziksel makullük       — değerlerin fiziksel sınırlar içinde kalması
    4. Çeşitlilik              — üretimlerin gerçek verinin çeşitliliğini koruması
    5. Aşağı-akış faydası      — TSTR-lite: sentetikle eğitilen basit sınıflayıcının
                                 gerçek veri üzerindeki başarısı
"""
import numpy as np
from sklearn.linear_model import LogisticRegression


def _stat_score(gen: np.ndarray, real: np.ndarray) -> float:
    gm, gs = gen.mean(axis=(0, 1)), gen.std(axis=(0, 1))
    rm, rs = real.mean(axis=(0, 1)), real.std(axis=(0, 1))
    d = np.mean(np.abs(gm - rm) / (rs + 1e-6)) + np.mean(np.abs(gs - rs) / (rs + 1e-6))
    return float(np.exp(-0.5 * d))


def _spectral_score(gen: np.ndarray, real: np.ndarray) -> float:
    def spec(x):  # gerilim kanalının ortalama genlik spektrumu
        return np.abs(np.fft.rfft(x[:, :, 0], axis=1)).mean(axis=0)
    a, b = spec(gen), spec(real)
    cos = float(np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b) + 1e-9))
    return max(0.0, cos)


def _physical_score(gen: np.ndarray, z_bound: float = 6.0) -> float:
    return float(np.mean(np.abs(gen) < z_bound))


def _diversity_score(gen: np.ndarray, real: np.ndarray) -> float:
    def mean_pdist(x, k=200):
        f = x.reshape(len(x), -1)
        idx = np.random.default_rng(0).integers(0, len(f), size=(min(k, len(f) ** 2), 2))
        return float(np.mean(np.linalg.norm(f[idx[:, 0]] - f[idx[:, 1]], axis=1)))
    r = mean_pdist(real)
    g = mean_pdist(gen)
    return float(np.clip(g / (r + 1e-9), 0, 1))


def _flat(a: np.ndarray) -> np.ndarray:
    return a.reshape(len(a), -1)


def _auc(y_true: np.ndarray, score: np.ndarray) -> float:
    """ROC AUC — ayırt edilebilirlik (0,5 = şans, 1,0 = kusursuz).

    Sabit 0,5 eşikli doğruluk yerine AUC kullanılır: sentetikle eğitilen
    sınıflayıcının karar EŞİĞİ gerçek veride kayabilir (ölçüldü: sentetik
    pozitiflerde eşik yerinde, gerçek pozitiflerde sola kaymış). Eşik kayması
    bir kalibrasyon sorunudur; sorulan soru ise "sentetik veri sınıfı ayırt
    etmeyi öğretiyor mu?" — bu tam olarak AUC'nin ölçtüğü şeydir.
    """
    pos, neg = score[y_true == 1], score[y_true == 0]
    if len(pos) == 0 or len(neg) == 0:
        return 0.5
    # Mann-Whitney U ile AUC; eşitlikler 0,5 sayılır
    order = np.argsort(np.concatenate([pos, neg]), kind="mergesort")
    ranks = np.empty(len(order), dtype=float)
    ranks[order] = np.arange(1, len(order) + 1)
    all_s = np.concatenate([pos, neg])
    for v in np.unique(all_s):           # eşit skorlara ortalama rütbe
        m = all_s == v
        if m.sum() > 1:
            ranks[m] = ranks[m].mean()
    auc = (ranks[:len(pos)].sum() - len(pos) * (len(pos) + 1) / 2.0) / (
        len(pos) * len(neg))
    return float(np.clip(auc, 0.0, 1.0))


def _downstream_score(gen: np.ndarray, gen_y: np.ndarray,
                      real: np.ndarray, real_y: np.ndarray,
                      seed: int = 0) -> float:
    """TSTR: sentetikte eğit, GERÇEKTE sına — "bu veri işe yarıyor mu?".

    FaultVerse üretimi sınıf sınıf yaptığı için gen_y tek sınıf içerir; çok
    sınıflı bir sınıflayıcı kurulamaz. (Önceki sürüm bu durumda sabit 0,5
    döndürüyordu — yani boyut fiilen HİÇ ölçülmüyordu.) Bunun yerine sınıf
    bazında bire-karşı-hepsi sınavı kurulur:

        eğitim : sentetik c (pozitif) + gerçek diğer sınıflar (negatif, yarısı)
        sınama : gerçek  c (pozitif) + gerçek diğer sınıflar (negatif, kalanı)

    Pozitif taraf eğitimde SENTETİK, sınamada GERÇEK olduğundan ölçülen şey tam
    olarak aşağı-akış faydasıdır: sentetik örnekler, sınıfı gerçek veride
    tanımayı öğretiyor mu? Negatifler ikiye bölünür; aynı örnek hem eğitimde
    hem sınamada yer almaz (sızıntı yok).

    Dönen değer ROC AUC'dir: 0,5 = şans (fayda yok), 1,0 = kusursuz ayrım.
    Anlamlı bir sınav kurulamazsa (örnek yetersiz) yine 0,5 döner.
    """
    gen_y = np.asarray(gen_y).ravel()
    real_y = np.asarray(real_y).ravel()

    # Gelecekte tüm sınıflar birlikte üretilirse doğrudan çok sınıflı TSTR
    if len(np.unique(gen_y)) >= 2 and len(np.unique(real_y)) >= 2:
        clf = LogisticRegression(max_iter=1000, class_weight="balanced")
        clf.fit(_flat(gen), gen_y)
        return float(clf.score(_flat(real), real_y))

    if len(gen_y) == 0:
        return 0.5
    cls = int(gen_y[0])
    pos, neg = real[real_y == cls], real[real_y != cls]
    if len(gen) < 3 or len(pos) < 3 or len(neg) < 6:
        return 0.5  # anlamlı sınav kurulamıyor

    rng = np.random.default_rng(seed)
    perm = rng.permutation(len(neg))
    half = max(3, len(neg) // 2)
    neg_tr, neg_te = neg[perm[:half]], neg[perm[half:]]
    if len(neg_te) < 3:
        return 0.5

    # (1) FAYDA — sentetikle eğit, gerçek c'yi tanı
    X_tr = np.vstack([_flat(gen), _flat(neg_tr)])
    y_tr = np.r_[np.ones(len(gen)), np.zeros(len(neg_tr))]
    X_te = np.vstack([_flat(pos), _flat(neg_te)])
    y_te = np.r_[np.ones(len(pos)), np.zeros(len(neg_te))]
    clf = LogisticRegression(max_iter=1000, class_weight="balanced")
    clf.fit(X_tr, y_tr)
    utility = _auc(y_te, clf.decision_function(X_te))

    # (2) GERÇEKÇİLİK — sentetik c, gerçek c'den ayırt edilebiliyor mu?
    #
    # Tek başına fayda yanıltıcıdır: eğitimde negatif olarak yalnızca DİĞER
    # sınıflar görüldüğü için, gerçek c ile hiç ilgisi olmayan bir üretim de
    # ("negatif olmayan her şey pozitif" yan yolu) yüksek fayda alabilir —
    # ölçüldü: saf gürültü 1,00 çıkıyordu. Bu yüzden üretimin gerçek c'den
    # ayırt EDİLEMEZ olması da şart koşulur. AUC 0,5'e ne kadar yakınsa
    # (ayırt edilemiyor) o kadar iyi.
    # Ölçü, sentetik bulutun merkezinin gerçek c bulutunun merkezine, o bulutun
    # KENDİ yayılımı biriminde uzaklığıdır. Ayırt-edici sınıflayıcı yerine bu
    # seçildi: T×C boyutlu uzayda lineer ayırıcı en küçük farkı bile yakalar,
    # dolayısıyla iyi bir üretimi de kötü bir üretim gibi cezalandırır
    # (ölçüldü: gerçeğe çok yakın üretim 0,26 alıyordu). Normalize mesafe ise
    # "gerçek verinin doğal saçılımı kadar mı uzakta, yoksa çok mu uzakta?"
    # sorusunu kararlı biçimde yanıtlar.
    mu_g, mu_p = _flat(gen).mean(axis=0), _flat(pos).mean(axis=0)
    spread = float(np.linalg.norm(_flat(pos).std(axis=0)) + 1e-9)
    dist = float(np.linalg.norm(mu_g - mu_p)) / spread
    realism = float(np.exp(-dist))    # 0 uzaklık → 1,0 ; 1 yayılım → 0,37

    # Geometrik ortalama: iki koşuldan biri çökerse skor da çöker
    return float(np.sqrt(max(0.0, utility) * max(0.0, realism)))


def quality_report(gen: np.ndarray, gen_y: np.ndarray,
                   real: np.ndarray, real_y: np.ndarray) -> dict:
    scores = {
        "istatistiksel": _stat_score(gen, real),
        "spektral": _spectral_score(gen, real),
        "fiziksel": _physical_score(gen),
        "cesitlilik": _diversity_score(gen, real),
        "asagi_akis": _downstream_score(gen, gen_y, real, real_y),
    }
    scores["genel"] = float(np.mean(list(scores.values())))
    return scores
