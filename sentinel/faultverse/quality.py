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


def _downstream_score(gen: np.ndarray, gen_y: np.ndarray,
                      real: np.ndarray, real_y: np.ndarray) -> float:
    """TSTR-lite: sentetikte eğit, gerçekte test — çok sınıflı doğruluk."""
    if len(np.unique(gen_y)) < 2 or len(np.unique(real_y)) < 2:
        return 0.5
    clf = LogisticRegression(max_iter=500)
    clf.fit(gen.reshape(len(gen), -1), gen_y)
    return float(clf.score(real.reshape(len(real), -1), real_y))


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
