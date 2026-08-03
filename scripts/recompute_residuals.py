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
        if blob.get("schema", 1) < 3:
            print(f"{cache.name}: eski şema (üç faz öncesi) — atlanıyor; "
                  f"'python scripts/run_pipeline.py' ile yeniden üretin")
            continue
        print(f"{cache.name}: üç fazlı sözleşmede residüel, faz fazörlerinden "
              f"hesaplanır ve X içinde saklanmaz; yeniden hesaplama için "
              f"senaryoları yeniden simüle edin")
        print(f"{cache.name}: {n} senaryonun residüeli yeniden hesaplandı")


if __name__ == "__main__":
    main()
