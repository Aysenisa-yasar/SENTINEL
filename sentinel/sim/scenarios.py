"""Arıza senaryosu simülasyonu.

Her senaryo T adımlık bir zaman penceresidir; her adımda pandapower güç akışı
çözülür ve düğüm ölçümleri (vm, va, p, q) toplanır. Arıza, pencerenin ortasında
başlar ve sona kadar sürer. Arıza elemanının çektiği güç ölçümlerden GİZLENİR:
sensörler arızayı doğrudan görmez, yalnızca etkisini (gerilim çökmesi, akış
değişimi) görür. Kirchhoff residüeli bu gizli tutarsızlığı ölçümlerden yakalar
— fizik-bilgili öğrenmenin temel sinyali budur.
"""
import copy
from dataclasses import dataclass, field

import numpy as np
import pandapower as pp

from ..config import SimConfig
from .networks import Grid

CHANNELS = ["vm_pu", "va_degree", "p_mw", "q_mvar"]


@dataclass
class Scenario:
    X: np.ndarray          # [N, T, 4] gürültülü TAM ölçümler (maske veri katmanında uygulanır)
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


def kirchhoff_residual(vm: np.ndarray, va_deg: np.ndarray, p_mw: np.ndarray,
                       q_mvar: np.ndarray, grid: Grid,
                       noise_vm: float = 0.0005) -> np.ndarray:
    """Gürültülü ölçümlerden düğüm başına güç akışı residüeli (SNR-normalize).

    r_i = | V_i (Y V)_i* - S_i^meas |  — sağlıklı ve gözlemlenen sistemde ~gürültü
    seviyesinde kalır; gizli arıza enjeksiyonu veya topoloji değişimi (hat
    kopması) residüeli arıza düğümünde büyütür. Ham residüel, ölçüm gürültüsünün
    admitansla (|Y_ii|·σ_vm) büyümesine açıktır; bu yüzden düğüm başına beklenen
    gürültü seviyesine bölerek boyutsuz bir SNR skoruna çevrilir.
    """
    idx = grid.ppc_index
    V = np.zeros(grid.ybus.shape[0], dtype=complex)
    V[idx] = vm * np.exp(1j * np.deg2rad(va_deg))
    s_calc = V * np.conj(grid.ybus @ V)
    s_meas = np.zeros_like(V)
    # birleşik (fused) baralar aynı ppc düğümüne düşer → güçler toplanır
    np.add.at(s_meas, idx, -(p_mw + 1j * q_mvar) / grid.base_mva)
    raw = np.abs(s_calc - s_meas)[idx]
    noise_floor = np.abs(np.diag(grid.ybus))[idx] * noise_vm + 1e-3
    return (raw / noise_floor).astype(np.float32)


def _base_profile(rng, T: int) -> np.ndarray:
    """Günlük benzeri yük profili + rastgele yürüyüş."""
    phase = rng.uniform(0, 2 * np.pi)
    prof = 0.85 + 0.2 * np.sin(2 * np.pi * np.arange(T) / T + phase)
    prof += np.cumsum(rng.normal(0, 0.01, T))
    return np.clip(prof, 0.5, 1.3)


def simulate_scenario(grid: Grid, fault_type: int, cfg: SimConfig, rng,
                      fault_bus: int | None = None) -> Scenario | None:
    """Tek senaryoyu simüle eder; güç akışı yakınsamazsa None döner."""
    net = copy.deepcopy(grid.net)
    T = cfg.T
    bus_pos = {b: i for i, b in enumerate(net.bus.index)}
    n = len(net.bus)

    base_p = net.load.p_mw.values.copy()
    base_q = net.load.q_mvar.values.copy()
    mean_load = max(float(np.mean(base_p)), 1e-3)
    profile = _base_profile(rng, T)
    jitter = rng.normal(1.0, 0.02, size=(T, len(net.load)))

    t_f = int(rng.integers(*cfg.fault_onset_range)) if fault_type != 0 else T + 1
    severity = float(rng.uniform(0.5, 2.5)) if fault_type != 0 else 0.0

    # kısmi gözlenebilirlik: maske simülasyonu ETKİLEMEZ, yalnızca gözlem katmanıdır
    coverage = float(rng.choice(cfg.sensor_coverage_levels))
    sensor_mask = sample_sensor_mask(net, coverage, rng)

    # arıza elemanı / hattı hazırlığı
    fault_load_idx = None
    outage_line = None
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
            fault_load_idx = pp.create_load(net, bus=fb, p_mw=0.0, q_mvar=0.0,
                                            name="_hidden_fault")
        y_bus = bus_pos[fb]
    else:
        y_bus = -1

    X = np.zeros((n, T, 4), dtype=np.float32)
    R = np.zeros((n, T), dtype=np.float32)

    for t in range(T):
        net.load.loc[net.load.index[:len(base_p)], "p_mw"] = base_p * profile[t] * jitter[t]
        net.load.loc[net.load.index[:len(base_q)], "q_mvar"] = base_q * profile[t] * jitter[t]

        active = fault_type != 0 and t >= t_f
        if active:
            if fault_type == 1:      # kısa devre: ani büyük gizli çekiş
                p_x = severity * 3.0 * mean_load
                q_x = 0.6 * p_x
            elif fault_type == 3:    # aşırı yük: rampa
                frac = (t - t_f + 1) / max(T - t_f, 1)
                p_x = severity * 2.0 * mean_load * frac
                q_x = 0.4 * p_x
            elif fault_type == 4:    # faz dengesizliği: salınımlı çekiş
                osc = 0.5 + 0.5 * np.sin(2 * np.pi * 0.35 * (t - t_f))
                p_x = severity * 1.5 * mean_load * osc
                q_x = severity * 0.8 * mean_load * (1 - osc)
            else:
                p_x = q_x = 0.0
            if fault_load_idx is not None:
                net.load.at[fault_load_idx, "p_mw"] = p_x
                net.load.at[fault_load_idx, "q_mvar"] = q_x
            if outage_line is not None:
                net.line.at[outage_line, "in_service"] = False

        try:
            pp.runpp(net, numba=False, max_iteration=30)
        except Exception:
            return None

        # enerjisiz kalan baralar (hat kopması) NaN döner → sensör 0 okur
        vm = np.nan_to_num(net.res_bus.vm_pu.values.copy(), nan=0.0)
        va = np.nan_to_num(net.res_bus.va_degree.values.copy(), nan=0.0)
        p = np.nan_to_num(net.res_bus.p_mw.values.copy(), nan=0.0)
        q = np.nan_to_num(net.res_bus.q_mvar.values.copy(), nan=0.0)

        # sensörler gizli arıza elemanını görmez → ölçümden düş
        if fault_load_idx is not None and active:
            fb_row = bus_pos[int(net.load.at[fault_load_idx, "bus"])]
            p[fb_row] -= float(net.res_load.at[fault_load_idx, "p_mw"])
            q[fb_row] -= float(net.res_load.at[fault_load_idx, "q_mvar"])

        # ölçüm gürültüsü
        vm_n = vm + rng.normal(0, cfg.noise_vm, n)
        va_n = va + rng.normal(0, cfg.noise_va, n)
        p_n = p * (1 + rng.normal(0, cfg.noise_pq, n))
        q_n = q * (1 + rng.normal(0, cfg.noise_pq, n))

        X[:, t, 0], X[:, t, 1], X[:, t, 2], X[:, t, 3] = vm_n, va_n, p_n, q_n
        R[:, t] = kirchhoff_residual(vm_n, va_n, p_n, q_n, grid, cfg.noise_vm)

    return Scenario(X=X, residual=R, y_type=fault_type, y_bus=y_bus,
                    severity=severity, topology=grid.name, sensor_mask=sensor_mask,
                    provenance={"source": "real_sim", "coverage": coverage})


def generate_split(grid: Grid, n_scenarios: int, class_weights, cfg: SimConfig,
                   seed: int) -> list[Scenario]:
    """Bir veri bölmesi (train/val/test) için senaryo listesi üretir."""
    rng = np.random.default_rng(seed)
    counts = rng.multinomial(n_scenarios, np.array(class_weights) / np.sum(class_weights))
    out = []
    for cls, cnt in enumerate(counts):
        made = 0
        attempts = 0
        while made < cnt and attempts < cnt * 4 + 20:
            attempts += 1
            sc = simulate_scenario(grid, cls, cfg, rng)
            if sc is not None:
                out.append(sc)
                made += 1
    rng.shuffle(out)
    return out
