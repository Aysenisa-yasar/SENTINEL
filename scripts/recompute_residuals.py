"""Önbellekteki senaryoların residüellerini, düzeltilmiş nominal Ybus ile
ölçümlerden yeniden hesaplar (güç akışını tekrar koşmadan)."""
import sys
from pathlib import Path

import numpy as np
import torch

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from sentinel.config import DATA_DIR, SimConfig
from sentinel.sim.networks import load_grid
from sentinel.sim.scenarios import kirchhoff_residual


def main():
    scfg = SimConfig()
    grids = {"ieee33": load_grid("ieee33"), "cigre_mv": load_grid("cigre_mv")}
    for cache in [DATA_DIR / "processed.pt", DATA_DIR / "processed_quick.pt"]:
        if not cache.exists():
            continue
        blob = torch.load(cache, weights_only=False)
        n = 0
        for split, scenarios in blob["scen"].items():
            for s in scenarios:
                g = grids[s.topology]
                for t in range(s.X.shape[1]):
                    s.residual[:, t] = kirchhoff_residual(
                        s.X[:, t, 0], s.X[:, t, 1], s.X[:, t, 2], s.X[:, t, 3],
                        g, scfg.noise_vm)
                n += 1
        torch.save(blob, cache)
        print(f"{cache.name}: {n} senaryonun residüeli yeniden hesaplandı")


if __name__ == "__main__":
    main()
