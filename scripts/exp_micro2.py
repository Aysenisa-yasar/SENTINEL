"""Ön-uçuş: sentetik trafolu fiderleri doğrula (deney 2)."""
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from sentinel.config import SimConfig
from sentinel.sim.networks import load_grid
from sentinel.sim.scenarios import generate_split, silence_solver_noise


def main():
    silence_solver_noise()
    scfg = SimConfig()
    for name in ("synth_t1", "synth_t2"):
        g = load_grid(name)
        n_tr = len(g.net.trafo)
        n_ld = len(g.net.asymmetric_load)
        print(f"{name}: {g.n_nodes} bara, {g.edge_index.shape[1]//2} kenar, "
              f"{n_tr} trafo, {n_ld} yük, r2_mask sıfır={int((g.r2_mask==0).sum())}",
              flush=True)
        t0 = time.time()
        s = generate_split(g, 5, scfg.train_class_weights, scfg, seed=7)
        print(f"  {len(s)} senaryo {time.time()-t0:.0f} sn "
              f"(senaryo başına {(time.time()-t0)/max(len(s),1):.1f} sn)", flush=True)
        assert len(s) >= 4, f"{name}: senaryo üretimi eksik ({len(s)}/5)"
    print("ÖN-UÇUŞ OK", flush=True)


if __name__ == "__main__":
    main()
