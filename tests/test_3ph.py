# -*- coding: utf-8 -*-
"""Üç fazlı simülasyon doğrulamaları.

    python tests/test_3ph.py

1. Residüel geriye uyum: dengeli durumda yeni (faz bazlı) tanım, eski tek fazlı
   formüle birebir indirgenir.
2. Sınıf imzaları fiziksel olarak ayrışıyor mu (V2 / V0 düzlemi).
3. Sızıntısızlık: geçerli düğümde residüel, maskeli ölçümden bağımsız kalır.
"""
import sys
import warnings
from pathlib import Path

import numpy as np

warnings.filterwarnings("ignore")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from sentinel.config import SimConfig
from sentinel.sim.networks import load_grid
from sentinel.sim.scenarios import (kirchhoff_residual, sample_sensor_mask,
                                    sequence_transform, simulate_scenario)

CLS = ["sağlıklı", "kısa devre", "hat kopması", "aşırı yük", "faz dengesizliği"]
fails = []


def check(ok: bool, msg: str):
    print(("OK   " if ok else "FAIL ") + msg)
    if not ok:
        fails.append(msg)


def legacy_residual(vm, va_deg, p_mw, q_mvar, grid, noise_vm):
    """Üç faz öncesi (tek fazlı) residüel tanımı — referans."""
    idx = grid.ppc_index
    V = np.zeros(grid.ybus.shape[0], dtype=complex)
    V[idx] = vm * np.exp(1j * np.deg2rad(va_deg))
    s_calc = V * np.conj(grid.ybus @ V)
    s_meas = np.zeros_like(V)
    np.add.at(s_meas, idx, -(p_mw + 1j * q_mvar) / grid.base_mva)
    raw = np.abs(s_calc - s_meas)[idx]
    noise_floor = np.abs(np.diag(grid.ybus))[idx] * noise_vm + 1e-3
    return (raw / noise_floor).astype(np.float32)


print("=" * 62)
print("1. RESIDUEL GERIYE UYUM (dengeli durumda eski == yeni)")
print("=" * 62)
for gname in ["ieee33", "cigre_mv"]:
    grid = load_grid(gname)
    n = grid.n_nodes
    rng = np.random.default_rng(7)
    # dengeli üç fazlı ölçüm kurgusu
    vm1 = 0.95 + rng.uniform(0, 0.06, n)
    va1 = rng.uniform(-3, 3, n)
    p_tot = rng.uniform(-0.4, 0.4, n)
    q_tot = rng.uniform(-0.2, 0.2, n)

    vm3 = np.stack([vm1, vm1, vm1])
    va3 = np.stack([va1, va1 - 120.0, va1 + 120.0])
    p3 = np.stack([p_tot / 3] * 3)
    q3 = np.stack([q_tot / 3] * 3)

    vph = vm3 * np.exp(1j * np.deg2rad(va3))
    new = kirchhoff_residual(vph, p3 + 1j * q3, grid, 0.0005)
    old = legacy_residual(vm1, va1, p_tot, q_tot, grid, 0.0005)
    rel = np.max(np.abs(new - old) / (np.abs(old) + 1e-9))
    check(rel < 1e-4, f"[{gname}] dengeli durumda bağıl fark {rel:.2e} (< 1e-4)")

print()
print("=" * 62)
print("2. SINIF IMZALARI (arıza düğümünde V2 ve V0, arıza sonrası ortalama)")
print("=" * 62)
cfg = SimConfig()
for gname in ["ieee33", "cigre_mv"]:
    grid = load_grid(gname)
    print(f"\n--- {gname} ---")
    print(f"{'sınıf':<20}{'V2/V1 %':>10}{'V0/V1 %':>10}{'|V1| pu':>10}{'n':>5}")
    sig = {}
    for cls in range(5):
        rows = []
        rng = np.random.default_rng(100 + cls)
        tries = 0
        while len(rows) < 6 and tries < 30:
            tries += 1
            sc = simulate_scenario(grid, cls, cfg, rng)
            if sc is None:
                continue
            node = sc.y_bus if sc.y_bus >= 0 else 0
            post = sc.X[node, cfg.fault_onset_range[1]:, :]   # arıza sonrası pencere
            rows.append([post[:, 4].mean(), post[:, 5].mean(), post[:, 0].mean()])
        if rows:
            m = np.mean(rows, axis=0)
            sig[cls] = m
            print(f"{CLS[cls]:<20}{m[0]:>10.2f}{m[1]:>10.2f}{m[2]:>10.3f}{len(rows):>5}")
        else:
            print(f"{CLS[cls]:<20}{'--- senaryo üretilemedi ---':>35}")

    # ayırt edicilik: faz dengesizliği V2 üretir ama V0 üretmez;
    # kısa devre ikisini birden üretir
    if 1 in sig and 4 in sig and 0 in sig:
        check(sig[4][0] > 3 * sig[0][0],
              f"[{gname}] faz dengesizliği V2'si sağlıklıdan belirgin yüksek "
              f"({sig[4][0]:.2f}% > 3×{sig[0][0]:.2f}%)")
        check(sig[1][1] > 2 * sig[4][1],
              f"[{gname}] kısa devre V0'ı faz dengesizliğinden yüksek "
              f"({sig[1][1]:.2f}% > 2×{sig[4][1]:.2f}%) — toprak yolu ayırt edici")
        if 3 in sig:
            check(sig[3][0] < sig[4][0],
                  f"[{gname}] aşırı yük V2'si faz dengesizliğinden düşük "
                  f"({sig[3][0]:.2f}% < {sig[4][0]:.2f}%)")

print()
print("=" * 62)
print("3. SIZINTISIZLIK (geçerli düğümde residüel maskeli ölçümden bağımsız)")
print("=" * 62)
for gname in ["ieee33", "cigre_mv"]:
    grid = load_grid(gname)
    rng = np.random.default_rng(5)
    sc = simulate_scenario(grid, 1, cfg, rng)
    if sc is None:
        check(False, f"[{gname}] senaryo üretilemedi")
        continue
    for cov in (0.3, 0.7):
        mask = sample_sensor_mask(grid.net, cov, rng)
        valid = grid.residual_validity(mask).astype(bool)
        n = grid.n_nodes
        # ham faz ölçümlerini yeniden kur (X pozitif bileşen tuttuğu için
        # sızıntı testini doğrudan residüel fonksiyonu üzerinde yapıyoruz)
        vm3 = np.stack([np.full(n, 0.98)] * 3) + rng.normal(0, 0.01, (3, n))
        va3 = np.stack([np.zeros(n), np.full(n, -120.0), np.full(n, 120.0)])
        p3 = rng.uniform(-0.2, 0.2, (3, n))
        q3 = rng.uniform(-0.1, 0.1, (3, n))
        vph = vm3 * np.exp(1j * np.deg2rad(va3))
        r_ref = kirchhoff_residual(vph, p3 + 1j * q3, grid, cfg.noise_vm)

        hid = mask < 0.5
        vm2, va2, p2, q2 = vm3.copy(), va3.copy(), p3.copy(), q3.copy()
        vm2[:, hid] = rng.uniform(0.2, 2.0, (3, int(hid.sum())))
        va2[:, hid] = rng.uniform(-90, 90, (3, int(hid.sum())))
        p2[:, hid] = rng.uniform(-5, 5, (3, int(hid.sum())))
        q2[:, hid] = rng.uniform(-5, 5, (3, int(hid.sum())))
        vph2 = vm2 * np.exp(1j * np.deg2rad(va2))
        r_alt = kirchhoff_residual(vph2, p2 + 1j * q2, grid, cfg.noise_vm)

        diff = float(np.abs(r_ref[valid] - r_alt[valid]).max()) if valid.any() else 0.0
        check(diff < 1e-6, f"[{gname}] kapsama %{cov*100:.0f}: "
                           f"{int(valid.sum())}/{n} geçerli düğüm, sızıntı farkı {diff:.1e}")

print()
print("=" * 62)
print("SONUÇ:", "TÜM TESTLER GEÇTİ" if not fails else f"{len(fails)} BAŞARISIZ")
for f in fails:
    print("  -", f)
sys.exit(1 if fails else 0)
