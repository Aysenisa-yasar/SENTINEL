"""Nadir sınıfın sentetik kalitesini kurtarma deneyi (H1'in kök nedeni).

Ölçülen sorun: faz dengesizliği sınıfının aşağı-akış faydası 0,464 — şansın
altında, yani üretilen veri o sınıfı öğretmiyor. Eğitim kümesinde bu sınıftan
yalnızca 12 gerçek örnek var (diğerlerinde 86-102). VAE 12 örnekten öğrenemiyor;
H1'in başarısızlığı buradan geliyor.

İki kaldıraç ayrı ayrı ve birlikte ölçülür:
  1. VERİ  — nadir sınıftan ek gerçek senaryo üretmek (simülasyon ucuz)
  2. AYAR  — mod çöküşünü kırmak için beta (KL ağırlığı) ve latent boyutu

Kullanım:
    python scripts/exp_rare_class.py                 # tam deney
    python scripts/exp_rare_class.py --n-rare 150    # daha fazla nadir örnek
"""
import argparse
import json
import sys
import time
from dataclasses import replace
from pathlib import Path

import numpy as np
import torch

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from sentinel import FAULT_CLASSES
from sentinel.config import DATA_DIR, OUT_DIR, SimConfig, VAEConfig
from sentinel.data.dataset import healthy_stats
from sentinel.faultverse.quality import quality_report
from sentinel.faultverse.vae import generate, train_vae
from sentinel.sim.networks import load_grid
from sentinel.sim.scenarios import generate_split, silence_solver_noise

RARE = 4  # faz dengesizliği


def log(m):
    line = f"[{time.strftime('%H:%M:%S')}] {m}"
    try:
        print(line, flush=True)
    except UnicodeEncodeError:
        e = sys.stdout.encoding or "ascii"
        print(line.encode(e, "replace").decode(e), flush=True)


def windows(scen, stats):
    """Arızalı düğüm pencereleri → VAE eğitim girdisi."""
    faulty = [s for s in scen if s.y_type > 0]
    X = np.stack([
        np.clip((s.X[s.y_bus] - stats.mean[s.y_bus]) / stats.std[s.y_bus], -8, 8)
        for s in faulty])
    y = np.array([s.y_type for s in faulty])
    sev = np.array([s.severity for s in faulty], dtype=np.float32)
    return X, y, sev


def evaluate_config(X, y, sev, vcfg, n_gen, label):
    """VAE'yi eğit, her sınıf için kalite kartını çıkar."""
    t0 = time.time()
    vae = train_vae(torch.tensor(X, dtype=torch.float32),
                    torch.tensor(y, dtype=torch.long),
                    torch.tensor(sev, dtype=torch.float32), vcfg)
    rng = np.random.default_rng(vcfg.seed)
    out = {}
    for cls in range(1, 5):
        gen, _ = generate(vae, cls, n_gen, vcfg, rng)
        out[FAULT_CLASSES[cls]] = quality_report(
            gen.numpy(), np.full(n_gen, cls), X, y)
    r = out[FAULT_CLASSES[RARE]]
    log(f"  {label}: nadir asagi-akis {r['asagi_akis']:.3f} | "
        f"cesitlilik {r['cesitlilik']:.3f} | genel {r['genel']:.3f} "
        f"[{time.time()-t0:.0f}sn]")
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n-rare", type=int, default=120,
                    help="nadir sınıftan üretilecek ek gerçek senaryo")
    ap.add_argument("--epochs", type=int, default=120)
    ap.add_argument("--n-gen", type=int, default=120)
    args = ap.parse_args()

    silence_solver_noise()
    scfg = SimConfig()
    base_vcfg = replace(VAEConfig(), epochs=args.epochs)

    scen = torch.load(DATA_DIR / "processed.pt", weights_only=False)["scen"]
    train = scen["train"]
    stats = healthy_stats(train)
    X0, y0, sev0 = windows(train, stats)
    log(f"Taban egitim penceresi: {len(X0)} ornek, sinif dagilimi "
        f"{np.bincount(y0, minlength=5)[1:].tolist()}")

    # ---- 1) Nadir sınıftan ek gerçek senaryo (önbellekli) ----
    cache = DATA_DIR / f"exp_rare_{args.n_rare}.pt"
    if cache.exists():
        rare_scen = torch.load(cache, weights_only=False)["scen"]
        log(f"Nadir sinif onbellegi: {cache.name} ({len(rare_scen)} senaryo)")
    else:
        log(f"Nadir siniftan {args.n_rare} senaryo simule ediliyor...")
        t0 = time.time()
        grid = load_grid("ieee33")
        weights = [0.0] * 5
        weights[RARE] = 1.0          # yalnızca faz dengesizliği
        rare_scen = generate_split(grid, args.n_rare, weights, scfg,
                                   seed=scfg.seed + 500)
        torch.save({"scen": rare_scen}, cache)
        log(f"  {len(rare_scen)} senaryo ({time.time()-t0:.0f} sn) -> {cache.name}")

    Xr, yr, sevr = windows(rare_scen, stats)
    X1 = np.concatenate([X0, Xr])
    y1 = np.concatenate([y0, yr])
    sev1 = np.concatenate([sev0, sevr])
    log(f"Zenginlestirilmis: {len(X1)} ornek, sinif dagilimi "
        f"{np.bincount(y1, minlength=5)[1:].tolist()}")

    # ---- 2) Konfigürasyonlar ----
    results = {}
    log("")
    log("KONFIGURASYONLAR")
    results["taban (12 ornek, beta 0.5)"] = evaluate_config(
        X0, y0, sev0, base_vcfg, args.n_gen, "taban")
    results["+veri (beta 0.5)"] = evaluate_config(
        X1, y1, sev1, base_vcfg, args.n_gen, "+veri")
    results["+veri +beta 0.1"] = evaluate_config(
        X1, y1, sev1, replace(base_vcfg, beta=0.1), args.n_gen, "+veri +beta0.1")
    results["+veri +beta 0.1 +latent 32"] = evaluate_config(
        X1, y1, sev1, replace(base_vcfg, beta=0.1, latent=32), args.n_gen,
        "+veri +beta0.1 +latent32")

    # ---- 3) Özet ----
    log("")
    log("=" * 70)
    log(f"NADIR SINIF ({FAULT_CLASSES[RARE]}) — kabul esigi 0.55")
    log(f"{'konfigurasyon':32s} {'asagi-akis':>11s} {'cesitlilik':>11s} {'genel':>7s}")
    log("-" * 70)
    for name, res in results.items():
        r = res[FAULT_CLASSES[RARE]]
        flag = " GECTI" if r["asagi_akis"] >= 0.55 else ""
        log(f"{name:32s} {r['asagi_akis']:11.3f} {r['cesitlilik']:11.3f} "
            f"{r['genel']:7.3f}{flag}")

    (OUT_DIR / "exp_rare_class.json").write_text(
        json.dumps({"n_rare": args.n_rare, "epochs": args.epochs,
                    "results": results}, indent=2, ensure_ascii=False),
        encoding="utf-8")
    log("")
    log(f"Rapor: {OUT_DIR / 'exp_rare_class.json'}")


if __name__ == "__main__":
    main()
