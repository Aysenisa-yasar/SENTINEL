"""Sensör yerleşim stratejileri — aynı bütçeyle daha yüksek teşhis doğruluğu.

Gerekçe (ölçümle bulundu): 6-fider modeli TAM sensör kapsamasında görülmemiş
topolojide %77,8 tam-isabet yaparken, %30 kapsamada %23,5'e düşüyor. Yani
darboğaz model değil, ölçüm yerleşimidir.

Mekanizma: Kirchhoff residüeli r_i yalnızca i'nin VE tüm elektriksel
komşularının gerilimi ölçülüyorsa hesaplanabilir (Grid.residual_validity).
Sensörler şebekeye rastgele serpilirse bu koşul nadiren sağlanır — radyal
fiderde ortalama derece ~2 olduğundan %50 kapsamada bir düğümün residüelinin
geçerli olma olasılığı ≈ 0,5³ ≈ %12. Fizik bilgisi fiilen devre dışı kalır.

Bu modül sensörleri BİTİŞİK KÜMELER halinde konuşlandırır: aynı sensör sayısıyla
geçerli residüel sayısı büyük ölçüde artar. Saha pratiğiyle de uyumludur —
işletmeci ölçüm noktalarını fider fider devreye alır, şebekeye rastgele serpmez.

Stratejiler:
    random    — mevcut taban çizgisi (rastgele serpme)
    clustered — ext_grid'den başlayarak bitişik büyütme (rastgele tohumlu)
    greedy    — geçerli residüel sayısını açgözlü maksimize eden yerleşim
"""
import numpy as np


def _forced(net):
    """Daima ölçülü baralar: trafo merkezi (ext_grid)."""
    bus_pos = {b: i for i, b in enumerate(net.bus.index)}
    return sorted({bus_pos[b] for b in net.ext_grid.bus.values})


def _budget(net, coverage: float, forced) -> int:
    n = len(net.bus)
    return min(n, max(len(forced), int(round(coverage * n))))


def _neighbors(grid):
    """Elektriksel komşuluk listesi (yalnız Ybus kenarları)."""
    n = len(grid.net.bus)
    nb = [[] for _ in range(n)]
    ei = grid.phys_edge_index
    for s, d in zip(ei[0].tolist(), ei[1].tolist()):
        if s != d:
            nb[s].append(d)
    return nb


def place_sensors(grid, coverage: float, rng, strategy: str = "random") -> np.ndarray:
    """[N] sensör maskesi (1=ölçülü). ext_grid barası her stratejide ölçülüdür."""
    net = grid.net
    n = len(net.bus)
    forced = _forced(net)
    n_obs = _budget(net, coverage, forced)
    mask = np.zeros(n, dtype=np.float32)
    mask[forced] = 1.0
    if n_obs <= len(forced):
        return mask

    if strategy == "mixed":
        # yerleşim artırımı: model hem serpme hem kümeli yerleşimi görür.
        # Amaç, kümeli yerleşimin konum kazancını kaybetmeden serpmenin
        # tür/tespit başarısını korumak (ikisi ayrı ayrı ölçüldü, bkz.
        # outputs/exp_sensors.json).
        strategy = "clustered" if rng.random() < 0.5 else "random"

    if strategy == "random":
        rest = np.array([i for i in range(n) if mask[i] == 0])
        extra = rng.choice(rest, size=n_obs - len(forced), replace=False)
        mask[extra] = 1.0
        return mask

    nb = _neighbors(grid)

    if strategy == "clustered":
        # ext_grid'den bitişik büyüme; sınır boşalırsa yeni rastgele tohum
        frontier = list(forced)
        while mask.sum() < n_obs:
            cand = [j for i in frontier for j in nb[i] if mask[j] == 0]
            if not cand:
                rest = [i for i in range(n) if mask[i] == 0]
                if not rest:
                    break
                pick = int(rng.choice(rest))
            else:
                pick = int(rng.choice(cand))
            mask[pick] = 1.0
            frontier.append(pick)
        return mask

    if strategy == "greedy":
        # her adımda geçerli residüel sayısını en çok artıran düğümü ekle;
        # eşitlikte yüksek dereceli (dallanma) düğüm tercih edilir
        while mask.sum() < n_obs:
            best, best_key = None, None
            for i in range(n):
                if mask[i] > 0:
                    continue
                trial = mask.copy()
                trial[i] = 1.0
                key = (float(grid.residual_validity(trial).sum()), len(nb[i]))
                if best_key is None or key > best_key:
                    best, best_key = i, key
            if best is None:
                break
            mask[best] = 1.0
        return mask

    raise ValueError(f"bilinmeyen strateji: {strategy}")


def remask(scenarios, grid, strategy: str, seed: int = 0, n_layouts: int = 8):
    """Senaryoların sensör maskesini yeni stratejiyle yeniden üretir.

    Ölçümler senaryoda TAM kayıtlıdır; maske veri seti kurulurken uygulanır
    (dataset.to_graph_sample). Bu yüzden yerleşim değiştirmek için pahalı üç
    fazlı simülasyonu tekrarlamak gerekmez.

    Aynı kapsama seviyesi için n_layouts farklı yerleşim üretilip senaryolara
    dağıtılır: model tek bir yerleşime aşırı uyum sağlamaz, ama yerleşimlerin
    hepsi seçilen stratejinin karakterini taşır.
    """
    rng = np.random.default_rng(seed)
    cache: dict = {}
    for k, sc in enumerate(scenarios):
        cov = float(sc.provenance.get("coverage", 1.0))
        slot = k % n_layouts
        key = (round(cov, 3), slot)
        if key not in cache:
            cache[key] = place_sensors(grid, cov, rng, strategy)
        sc.sensor_mask = cache[key].copy()
        sc.provenance = dict(sc.provenance)
        sc.provenance["sensor_strategy"] = strategy
    return scenarios


def observability_report(grid, coverage: float, seed: int = 0,
                         strategies=("random", "clustered", "greedy"),
                         n_trials: int = 12) -> dict:
    """Strateji başına geçerli residüel oranı (fizik bilgisinin kullanılabilirliği)."""
    out = {}
    n = len(grid.net.bus)
    for s in strategies:
        rng = np.random.default_rng(seed)
        vals = []
        trials = 1 if s == "greedy" else n_trials
        for _ in range(trials):
            m = place_sensors(grid, coverage, rng, s)
            vals.append(float(grid.residual_validity(m).sum()) / n)
        out[s] = {"valid_residual_frac": float(np.mean(vals)),
                  "std": float(np.std(vals))}
    return out
