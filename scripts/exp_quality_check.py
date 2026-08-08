"""Düzeltilmiş aşağı-akış metriğini GERÇEK VAE çıktısı üzerinde ölçer.

Önceki sürümde bu boyut sabit 0,5 dönüyordu (sentetik veri sınıf sınıf
üretildiği için çok sınıflı sınıflayıcı kurulamıyordu). Bu script, VAE'yi
mevcut senaryolarla eğitip her sınıf için kalite kartını yeniden hesaplar —
böylece sentetik verinin gerçek aşağı-akış faydası ilk kez görünür.

Kullanım: python scripts/exp_quality_check.py [--epochs 120]
"""
import argparse
import json
import sys
from dataclasses import replace
from pathlib import Path

import numpy as np
import torch

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from sentinel import FAULT_CLASSES
from sentinel.config import DATA_DIR, OUT_DIR, VAEConfig
from sentinel.data.dataset import healthy_stats
from sentinel.faultverse.quality import quality_report
from sentinel.faultverse.vae import generate, train_vae
from sentinel.sim.scenarios import silence_solver_noise


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--epochs", type=int, default=120)
    ap.add_argument("--n-gen", type=int, default=120)
    args = ap.parse_args()

    silence_solver_noise()
    vcfg = replace(VAEConfig(), epochs=args.epochs)

    scen = torch.load(DATA_DIR / "processed.pt", weights_only=False)["scen"]
    train = scen["train"]
    stats = healthy_stats(train)

    faulty = [s for s in train if s.y_type > 0]
    sig = np.stack([
        np.clip((s.X[s.y_bus] - stats.mean[s.y_bus]) / stats.std[s.y_bus], -8, 8)
        for s in faulty])
    y = np.array([s.y_type for s in faulty])
    sev = np.array([s.severity for s in faulty], dtype=np.float32)
    print(f"Gerçek arıza penceresi: {len(sig)} örnek, sınıf dağılımı "
          f"{np.bincount(y, minlength=5)[1:].tolist()}", flush=True)

    print(f"VAE eğitiliyor ({vcfg.epochs} epoch)…", flush=True)
    vae = train_vae(torch.tensor(sig, dtype=torch.float32),
                    torch.tensor(y, dtype=torch.long),
                    torch.tensor(sev, dtype=torch.float32), vcfg)

    rng = np.random.default_rng(vcfg.seed)
    rows = {}
    print("\nKALİTE KARTI — düzeltilmiş aşağı-akış metriğiyle", flush=True)
    print(f"{'sınıf':20s} {'istat':>7s} {'spekt':>7s} {'fizik':>7s} "
          f"{'çeşit':>7s} {'AŞAĞI-AKIŞ':>11s} {'GENEL':>7s}", flush=True)
    print("-" * 72, flush=True)
    for cls in range(1, 5):
        gen_sig, _ = generate(vae, cls, args.n_gen, vcfg, rng)
        q = quality_report(gen_sig.numpy(), np.full(args.n_gen, cls), sig, y)
        rows[FAULT_CLASSES[cls]] = q
        try:
            print(f"{FAULT_CLASSES[cls]:20s} {q['istatistiksel']:7.3f} "
                  f"{q['spektral']:7.3f} {q['fiziksel']:7.3f} "
                  f"{q['cesitlilik']:7.3f} {q['asagi_akis']:11.3f} "
                  f"{q['genel']:7.3f}", flush=True)
        except UnicodeEncodeError:
            pass

    old = OUT_DIR / "faultverse_data_card.json"
    prev = json.loads(old.read_text(encoding="utf-8"))["sinif_kalite"] \
        if old.exists() else {}
    print("\nÖNCE / SONRA (aşağı-akış boyutu)", flush=True)
    for k, q in rows.items():
        before = prev.get(k, {}).get("asagi_akis")
        b = f"{before:.3f}" if before is not None else "  -  "
        print(f"  {k:20s} {b} -> {q['asagi_akis']:.3f}", flush=True)

    (OUT_DIR / "exp_quality_check.json").write_text(
        json.dumps({"epochs": vcfg.epochs, "n_gen": args.n_gen,
                    "sinif_kalite": rows}, indent=2, ensure_ascii=False),
        encoding="utf-8")
    print(f"\nRapor: {OUT_DIR / 'exp_quality_check.json'}", flush=True)


if __name__ == "__main__":
    main()
