"""Mikro duman testi: sim hızını ölç + karışık-topoloji eğitim kablolamasını doğrula."""
import sys
import time
from dataclasses import replace
from pathlib import Path

import torch

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from sentinel.config import DATA_DIR, ModelConfig, SimConfig, TrainConfig
from sentinel.data.dataset import build_dataset
from sentinel.evalx.experiments import train_and_eval
from sentinel.sim.networks import load_grid
from sentinel.sim.scenarios import generate_split, silence_solver_noise


def main():
    silence_solver_noise()
    scfg, mcfg = SimConfig(), ModelConfig()
    tcfg = replace(TrainConfig(), epochs=2)
    blob = torch.load(DATA_DIR / "processed_quick.pt", weights_only=False)
    scen = blob["scen"]
    g33, gmv = load_grid("ieee33"), load_grid("cigre_mv")

    t0 = time.time()
    g1 = load_grid("ieee33_v1")
    s1 = generate_split(g1, 6, scfg.train_class_weights, scfg, seed=99)
    dt = time.time() - t0
    print(f"SIM: {len(s1)} senaryo = {dt:.1f} sn -> senaryo basina {dt/max(len(s1),1):.1f} sn", flush=True)

    tr33, st33 = build_dataset(scen["train"], g33)
    v1tr, _ = build_dataset(s1, g1)
    test, _ = build_dataset(scen["test"], g33, st33)
    uns, _ = build_dataset(scen["unseen"], gmv)
    mixed = list(tr33) + list(v1tr)

    t0 = time.time()
    _, res = train_and_eval(mixed, mixed[:20], {"test": test, "unseen": uns}, mcfg, tcfg)
    print(f"TRAIN: 2 epoch, {len(mixed)} ornek (karisik topoloji) = {time.time()-t0:.0f} sn", flush=True)
    print(f"unseen loc {res['unseen']['loc_accuracy']:.3f} — kablolama OK", flush=True)


if __name__ == "__main__":
    main()
