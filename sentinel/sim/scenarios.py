"""Arıza senaryosu simülasyonu — ÜÇ FAZLI DENGESİZ.

Her senaryo T adımlık bir zaman penceresidir; her adımda pandapower'ın üç fazlı
dengesiz güç akışı (runpp_3ph) çözülür. Arıza, pencerenin ortasında başlar ve
sona kadar sürer. Arıza elemanının çektiği güç ölçümlerden GİZLENİR: sensörler
arızayı doğrudan görmez, yalnızca etkisini görür.

Arıza sınıfları artık FİZİKSEL OLARAK AYRIŞIR (vekil salınım değil):

    sınıf              |V1| çöküşü | negatif bileşen V2 | sıfır bileşen V0
    -------------------|------------|--------------------|------------------
    sağlıklı           |     -      |  ~doğal (%0,2)     |      ~0
    kısa devre (faz-   |   büyük    |     büyük          |    BÜYÜK
      toprak)          |            |                    |
    hat kopması        |   uçta     |     orta           |     orta
    aşırı yük          |   orta     |      ~0            |      ~0
    faz dengesizliği   |    ~0      |     büyük          |     ~0  ← ayırt edici

Toplamı sıfır olan faz kaydırması (bir faz artar, diğer ikisi düşer) toprak
yolu içermediği için V0 üretmez; faz-toprak kısa devresi ise hem V2 hem V0
üretir. Nadir sınıfın (faz dengesizliği) ayırt edilebilirliği bu gerçek fizik
imzasından gelir — H1 hipotezinin dayanağı budur.

Kirchhoff residüeli POZİTİF BİLEŞENDE hesaplanır ve dengeli durumda önceki
(tek fazlı) tanıma birebir indirgenir.
"""
import copy
import os
import warnings
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass, field

import numpy as np
import pandapower as pp

from ..config import SimConfig
from .networks import Grid, load_grid


def silence_solver_noise():
    """pandapower/numpy uyarılarını kapatır.

    Ölçüldü: üç fazlı çözümde uyarı üretimi tek başına 3 KAT yavaşlatıyor
    (686 ms → 230 ms/çözüm). Enerjisiz baralarda sıfıra bölme uyarıları
    beklenen davranıştır (nan_to_num ile ele alınır), bilgi taşımaz.
    """
    warnings.filterwarnings("ignore")
    np.seterr(all="ignore")

CHANNELS = ["vm1_pu", "va1_degree", "p_mw", "q_mvar", "v2_ratio_pct", "v0_ratio_pct"]
N_CHANNELS = len(CHANNELS)
# negatif bileşen residüel bacağının ağırlığı. Tarama (hit@1/hit@3, arıza
# barasının sapma sıralamasındaki yeri): 1.0'da aşırı yük %67/67'ye düşüyor
# (r2 dengeli arızada sinyalsiz gürültü), 0.6'da üç sınıf da dengeli:
# kısa devre %92/100, aşırı yük %92/92, faz dengesizliği %83/92
R2_SCALE = 0.6
A = np.exp(2j * np.pi / 3)   # 120° operatörü


def sequence_transform(xa, xb, xc):
    """Faz büyüklüklerinden simetrikli bileşenler (Fortescue): sıfır, pozitif, negatif."""
    return ((xa + xb + xc) / 3,
            (xa + A * xb + A * A * xc) / 3,
            (xa + A * A * xb + A * xc) / 3)


@dataclass
class Scenario:
    X: np.ndarray          # [N, T, 6] gürültülü TAM ölçümler (maske veri katmanında uygulanır)
    residual: np.ndarray   # [N, T]  Kirchhoff/güç akışı residüeli (pu)
    y_type: int            # 0=sağlıklı .. 4=faz dengesizliği
    y_bus: int             # arıza düğümü (yerel indeks), sağlıklıysa -1
    severity: float
    topology: str
    sensor_mask: np.ndarray | None = None  # [N] 1=sensör var; None → tam kapsama
    provenance: dict = field(default_factory=lambda: {"source": "real_sim"})


def sample_sensor_mask(net, coverage: float, rng) -> np.ndarray:
    """Kapsama oranına göre rastgele sensör yerleşimi; ext_grid barası daima ölçülü."""
    n = len(net.bus)
    bus_pos = {b: i for i, b in enumerate(net.bus.index)}
    forced = sorted({bus_pos[b] for b in net.ext_grid.bus.values})
    n_obs = min(n, max(len(forced), int(round(coverage * n))))
    mask = np.zeros(n, dtype=np.float32)
    mask[forced] = 1.0
    rest = np.array([i for i in range(n) if i not in set(forced)])
    if n_obs > len(forced):
        extra = rng.choice(rest, size=n_obs - len(forced), replace=False)
        mask[extra] = 1.0
    return mask


def kirchhoff_residual(vph: np.ndarray, sph: np.ndarray, grid: Grid,
                       noise_vm: float = 0.0005) -> np.ndarray:
    """Pozitif bileşende düğüm başına güç akışı residüeli (SNR-normalize).

    vph: [3, N] karmaşık faz gerilimleri (pu)
    sph: [3, N] karmaşık faz güçleri (MW + jMVAr, TÜKETİM işaretli — res_bus_3ph
         nasıl veriyorsa)

    Ölçülen faz gerilim ve güçlerinden faz akımları, oradan Fortescue ile
    pozitif bileşen akımı I1 çıkarılır; ağın söylediği akım Y·V1 ile ölçümün
    söylediği I1 karşılaştırılır:

        r_i = | V1_i (Y V1)_i* − V1_i I1_i* |

    Dengeli durumda bu ifade önceki tek fazlı tanıma BİREBİR indirgenir
    (bkz. tests/test_3ph.py). Gizli arıza enjeksiyonu veya topoloji değişimi
    residüeli arıza düğümünde büyütür. Ham residüel ölçüm gürültüsünün
    admitansla (|Y_ii|·σ_vm) büyümesine açıktır; düğüm başına beklenen gürültü
    seviyesine bölerek boyutsuz bir SNR skoruna çevrilir.
    """
    # faz akımları: I = conj(S_enjekte / V); 3 çarpanı üç fazlı pu tabanı içindir
    with np.errstate(divide="ignore", invalid="ignore"):
        iph = np.conj(3.0 * (-sph) / grid.base_mva / vph)
    iph = np.nan_to_num(iph, nan=0.0, posinf=0.0, neginf=0.0)

    i0, i1, i2 = sequence_transform(iph[0], iph[1], iph[2])
    v0, v1, v2 = sequence_transform(vph[0], vph[1], vph[2])

    idx = grid.ppc_index
    n_ppc = grid.ybus.shape[0]
    diag = np.abs(np.diag(grid.ybus))[idx]

    # --- pozitif bileşen: güç uyuşmazlığı (önceki tanım) ---
    V1 = np.zeros(n_ppc, dtype=complex)
    V1[idx] = v1
    I1 = np.zeros(n_ppc, dtype=complex)
    np.add.at(I1, idx, i1)   # fused baralar aynı ppc düğümüne düşer → toplanır
    r1 = np.abs((V1 * np.conj(grid.ybus @ V1) - V1 * np.conj(I1)))[idx]
    r1 = r1 / (diag * noise_vm + 1e-3)

    # --- negatif bileşen: AKIM uyuşmazlığı ---
    # Delta bağlı dengesizlik arızası net güç çekmez; pozitif bileşen residüeli
    # onu zor görür (ölçüldü: hit@1 %25). İmzası negatif bileşen ağındadır:
    # sağlıklı barada ağın söylediği akım Y·V2 ile ölçülen enjeksiyon I2 tutarlı,
    # gizli dengesizlik kaynağının barasında tutmaz. Güç yerine akım uyuşmazlığı
    # kullanılır ki küçük |V2| sinyali bir kez daha sönümlemesin. Hat için
    # Y2 = Y1 (pasif eleman); trafolar için yaklaşıklıktır.
    V2 = np.zeros(n_ppc, dtype=complex)
    V2[idx] = v2
    I2 = np.zeros(n_ppc, dtype=complex)
    np.add.at(I2, idx, i2)
    r2 = np.abs(((grid.ybus @ V2) - I2))[idx]
    r2 = r2 / (diag * noise_vm + 1e-3)

    # trafo baralarında r2 güvenilmez (Y2≈Y1 yaklaşımı bozulur) → maskele
    if grid.r2_mask is not None:
        r2 = r2 * grid.r2_mask

    # iki bacağın MAKSİMUMU: r1 kısa devre/aşırı yükü, r2 faz dengesizliğini
    # tepeler. Toplam yerine maksimum: dengeli arızada r2 sinyalsiz gürültüdür
    # ve toplanırsa r1'in tepesini bulanıklaştırır (ölçüldü: aşırı yük hit@3
    # %100→%67); maksimumda her düğümde sinyal taşıyan bacak konuşur, öbürünün
    # gürültüsü tepeyi kaydırmaz
    return np.maximum(r1, R2_SCALE * r2).astype(np.float32)


def _base_profile(rng, T: int) -> np.ndarray:
    """Günlük benzeri yük profili + rastgele yürüyüş."""
    phase = rng.uniform(0, 2 * np.pi)
    prof = 0.85 + 0.2 * np.sin(2 * np.pi * np.arange(T) / T + phase)
    prof += np.cumsum(rng.normal(0, 0.01, T))
    return np.clip(prof, 0.5, 1.3)


PH_P = ["p_a_mw", "p_b_mw", "p_c_mw"]
PH_Q = ["q_a_mvar", "q_b_mvar", "q_c_mvar"]


def simulate_scenario(grid: Grid, fault_type: int, cfg: SimConfig, rng,
                      fault_bus: int | None = None) -> Scenario | None:
    """Tek senaryoyu üç fazlı dengesiz çözer; yakınsamazsa None döner."""
    net = copy.deepcopy(grid.net)
    T = cfg.T
    bus_pos = {b: i for i, b in enumerate(net.bus.index)}
    n = len(net.bus)

    al = net.asymmetric_load
    n_load = len(al)
    base_p = al[PH_P].values.astype(float).copy()      # [L, 3]
    base_q = al[PH_Q].values.astype(float).copy()
    load_rows = list(al.index)

    profile = _base_profile(rng, T)
    jitter = rng.normal(1.0, 0.02, size=(T, n_load))
    # doğal faz eşitsizliği: gerçek fiderlerde fazlara eşit yük düşmez
    w = 1.0 + rng.normal(0, cfg.phase_jitter, size=(n_load, 3))
    w = np.clip(w, 0.4, 1.6)
    w = w / w.sum(axis=1, keepdims=True) * 3.0          # ortalaması 1 kalsın

    t_f = int(rng.integers(*cfg.fault_onset_range)) if fault_type != 0 else T + 1
    severity = float(rng.uniform(0.5, 2.5)) if fault_type != 0 else 0.0

    # kısmi gözlenebilirlik: maske simülasyonu ETKİLEMEZ, yalnızca gözlem katmanıdır
    coverage = float(rng.choice(cfg.sensor_coverage_levels))
    sensor_mask = sample_sensor_mask(net, coverage, rng)

    # arıza elemanı / hattı hazırlığı
    fault_idx = None
    outage_line = None
    fault_phase = int(rng.integers(0, 3))               # etkilenen faz (A/B/C)
    if fault_type != 0:
        candidates = grid.candidate_fault_buses()
        if fault_type == 2:  # hat kopması: radyalite kırılmasın diye uç hatları tercih et
            in_service = net.line[net.line.in_service]
            leaf_lines = [li for li, ln in in_service.iterrows()
                          if (in_service.from_bus == ln.to_bus).sum() +
                             (in_service.to_bus == ln.to_bus).sum() == 1]
            pool = leaf_lines if leaf_lines else list(in_service.index)
            outage_line = int(rng.choice(pool))
            fb = int(net.line.at[outage_line, "to_bus"])
        else:
            fb = int(fault_bus if fault_bus is not None else rng.choice(candidates))
            # BAĞLANTI TÜRÜ ARIZA FİZİĞİNİ BELİRLER:
            #   wye (yıldız, topraklı) → toprak yolu var  → V0 üretir (kısa devre)
            #   delta (üçgen)          → toprak yolu yok  → yalnız V2 (dengesizlik)
            conn = "delta" if fault_type == 4 else "wye"
            fault_idx = pp.create_asymmetric_load(
                net, bus=fb, type=conn, p_a_mw=0.0, p_b_mw=0.0, p_c_mw=0.0,
                q_a_mvar=0.0, q_b_mvar=0.0, q_c_mvar=0.0, name="_hidden_fault")
        y_bus = bus_pos[fb]
    else:
        y_bus = -1

    # arıza büyüklüğü barada hesaplanan IEC 60909 akımına göre ölçeklenir
    mag = 0.0
    if fault_type in (1, 3, 4):
        scale = float(grid.fault_scale[y_bus]) if grid.fault_scale is not None else 1.0
        mag = (severity / 2.5) * scale * cfg.fault_headroom

    X = np.zeros((n, T, N_CHANNELS), dtype=np.float32)
    R = np.zeros((n, T), dtype=np.float32)

    for t in range(T):
        step_p = base_p * w * (profile[t] * jitter[t])[:, None]
        step_q = base_q * w * (profile[t] * jitter[t])[:, None]
        for c, col in enumerate(PH_P):
            al.loc[load_rows, col] = step_p[:, c]
        for c, col in enumerate(PH_Q):
            al.loc[load_rows, col] = step_q[:, c]

        active = fault_type != 0 and t >= t_f
        if active:
            fp = np.zeros(3)
            fq = np.zeros(3)
            if fault_type == 1:
                # faz-toprak kısa devresi: tek fazda ağır çekiş → hem V2 hem V0
                fp[fault_phase] = mag
                fq[fault_phase] = 0.25 * mag
            elif fault_type == 3:
                # aşırı yük: dengeli rampa → yalnız V1 çöker, V2/V0 ~0
                frac = (t - t_f + 1) / max(T - t_f, 1)
                fp[:] = mag * frac / 3.0
                fq[:] = 0.4 * mag * frac / 3.0
            elif fault_type == 4:
                # faz dengesizliği: delta bağlı, toplamı sıfır faz kaydırması →
                # yalnız V2, toprak yolu olmadığı için V0 üretmez (ayırt edici).
                # Net güç eklemediğinden yakınsamayı zorlamaz, katsayı yüksek.
                osc = 0.6 + 0.4 * np.sin(2 * np.pi * 0.35 * (t - t_f))
                amp = mag * osc * 1.6
                fp[:] = -amp / 2.0
                fp[fault_phase] = amp
                fq[:] = -0.3 * amp / 2.0
                fq[fault_phase] = 0.3 * amp
            if fault_idx is not None:
                for c, col in enumerate(PH_P):
                    net.asymmetric_load.at[fault_idx, col] = fp[c]
                for c, col in enumerate(PH_Q):
                    net.asymmetric_load.at[fault_idx, col] = fq[c]
            if outage_line is not None:
                net.line.at[outage_line, "in_service"] = False

        try:
            pp.runpp_3ph(net, max_iteration=30)
        except Exception:
            return None

        r3 = net.res_bus_3ph
        # enerjisiz kalan baralar (hat kopması) NaN döner → sensör 0 okur
        vm = np.nan_to_num(r3[["vm_a_pu", "vm_b_pu", "vm_c_pu"]].values.T, nan=0.0)
        va = np.nan_to_num(r3[["va_a_degree", "va_b_degree", "va_c_degree"]].values.T, nan=0.0)
        p = np.nan_to_num(r3[PH_P].values.T, nan=0.0)          # [3, N]
        q = np.nan_to_num(r3[PH_Q].values.T, nan=0.0)

        # sensörler gizli arıza elemanını görmez → ölçümden düş
        if fault_idx is not None and active:
            fb_row = bus_pos[int(net.asymmetric_load.at[fault_idx, "bus"])]
            res = net.res_asymmetric_load_3ph
            for c, (pc, qc) in enumerate(zip(PH_P, PH_Q)):
                p[c, fb_row] -= float(res.at[fault_idx, pc])
                q[c, fb_row] -= float(res.at[fault_idx, qc])

        # ölçüm gürültüsü (faz bazında — sensörler fazları ayrı ölçer)
        vm_n = vm + rng.normal(0, cfg.noise_vm, (3, n))
        va_n = va + rng.normal(0, cfg.noise_va, (3, n))
        p_n = p * (1 + rng.normal(0, cfg.noise_pq, (3, n)))
        q_n = q * (1 + rng.normal(0, cfg.noise_pq, (3, n)))

        vph = vm_n * np.exp(1j * np.deg2rad(va_n))
        sph = p_n + 1j * q_n
        v0, v1, v2 = sequence_transform(vph[0], vph[1], vph[2])

        # enerjisiz barada (hat kopması) oran tanımsızdır: sensör üç fazda da
        # sıfır volt okur. Oranı patlatmak yerine 0 veriyoruz — arızayı zaten
        # |V1|≈0 kanalı gösterir; aksi hâlde sahte %100 dengesizlik imzası
        # doğar ve hat kopması fizikten değil artefakttan tanınırdı.
        live = np.abs(v1) > 0.05
        denom = np.maximum(np.abs(v1), 1e-6)
        X[:, t, 0] = np.abs(v1)
        X[:, t, 1] = np.rad2deg(np.angle(v1))
        X[:, t, 2] = p_n.sum(axis=0)
        X[:, t, 3] = q_n.sum(axis=0)
        X[:, t, 4] = np.where(live, np.clip(np.abs(v2) / denom * 100.0, 0, 100), 0.0)
        X[:, t, 5] = np.where(live, np.clip(np.abs(v0) / denom * 100.0, 0, 100), 0.0)
        R[:, t] = kirchhoff_residual(vph, sph, grid, cfg.noise_vm)

    return Scenario(X=X, residual=R, y_type=fault_type, y_bus=y_bus,
                    severity=severity, topology=grid.name, sensor_mask=sensor_mask,
                    provenance={"source": "real_sim", "coverage": coverage,
                                "fault_phase": "ABC"[fault_phase] if fault_type else None})


_WORKER: dict = {}


def _init_worker(grid_name: str):
    """Alt süreç başlangıcı: uyarıları sustur, şebekeyi bir kez kur."""
    silence_solver_noise()
    _WORKER["grid"] = load_grid(grid_name)


def _make_one(task):
    """Tek senaryo üretir; yakınsamazsa sınırlı sayıda yeniden dener."""
    cls, cfg, seed = task
    grid = _WORKER["grid"]
    rng = np.random.default_rng(seed)
    for _ in range(6):
        sc = simulate_scenario(grid, cls, cfg, rng)
        if sc is not None:
            return sc
    return None


def generate_split(grid: Grid, n_scenarios: int, class_weights, cfg: SimConfig,
                   seed: int, n_workers: int | None = None) -> list[Scenario]:
    """Bir veri bölmesi (train/val/test) için senaryo listesi üretir.

    Üç fazlı çözüm pahalıdır (~230 ms/adım); senaryolar birbirinden bağımsız
    olduğu için süreçler arasında paylaştırılır. Her senaryonun kendi tohumu
    vardır (SeedSequence) — yani sonuç, işçi sayısından BAĞIMSIZ olarak
    yeniden üretilebilirdir.
    """
    silence_solver_noise()
    rng = np.random.default_rng(seed)
    counts = rng.multinomial(n_scenarios, np.array(class_weights) / np.sum(class_weights))

    tasks = []
    children = np.random.SeedSequence(seed).spawn(int(counts.sum()))
    k = 0
    for cls, cnt in enumerate(counts):
        for _ in range(int(cnt)):
            tasks.append((cls, cfg, children[k]))
            k += 1

    if n_workers is None:
        n_workers = max(1, min(os.cpu_count() or 1, 8))

    if n_workers <= 1 or len(tasks) < 4:
        _WORKER["grid"] = grid
        out = [s for s in map(_make_one, tasks) if s is not None]
    else:
        with ProcessPoolExecutor(max_workers=n_workers, initializer=_init_worker,
                                 initargs=(grid.name,)) as ex:
            out = [s for s in ex.map(_make_one, tasks, chunksize=2) if s is not None]

    rng.shuffle(out)
    return out
