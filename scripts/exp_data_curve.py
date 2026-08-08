"""Veri miktarı ↔ sentetik kalite eğrisi: FaultVerse ne zaman işe yarar?

Ölçülen sorun: nadir sınıf (faz dengesizliği) yalnızca 12 gerçek örnekle
temsil ediliyor ve üretilen sentetik veri aşağı-akışta 0,464 alıyor — şansın
altında. Ek veriyle 0,619'a çıktığı görüldü. Bu script aradaki eşiği ölçer:

    "Bir sınıf için üretken model kurmanın anlamlı olduğu en az örnek sayısı
     nedir?"

Sonuç, hem H1'in hangi koşulda doğrulanabileceğini gösterir hem de sahada
uygulanabilir bir kural verir: sınıf başına N örnekten azsa üretken artırım
beklenen faydayı vermez.

Her ölçüm birden çok tohumla tekrarlanır (VAE eğitimi ve örnekleme rastgeledir);
eğri ortalama ± standart sapma olarak raporlanır.

Kullanım: python scripts/exp_data_curve.py [--seeds 3] [--epochs 120]
"""
import argparse
import json
import statistics as stx
import sys
import time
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

RARE = 4          # faz dengesizliği
THRESHOLD = 0.55  # kalite kabul eşiği


def log(m):
    line = f"[{time.strftime('%H:%M:%S')}] {m}"
    try:
        print(line, flush=True)
    except UnicodeEncodeError:
        e = sys.stdout.encoding or "ascii"
        print(line.encode(e, "replace").decode(e), flush=True)


def windows(scen, stats):
    faulty = [s for s in scen if s.y_type > 0]
    X = np.stack([
        np.clip((s.X[s.y_bus] - stats.mean[s.y_bus]) / stats.std[s.y_bus], -8, 8)
        for s in faulty])
    y = np.array([s.y_type for s in faulty])
    sev = np.array([s.severity for s in faulty], dtype=np.float32)
    return X, y, sev


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", type=int, default=3)
    ap.add_argument("--epochs", type=int, default=120)
    ap.add_argument("--n-gen", type=int, default=120)
    ap.add_argument("--rare-cache", type=int, default=120)
    args = ap.parse_args()

    silence_solver_noise()
    base = replace(VAEConfig(), epochs=args.epochs)

    scen = torch.load(DATA_DIR / "processed.pt", weights_only=False)["scen"]
    stats = healthy_stats(scen["train"])
    X0, y0, sev0 = windows(scen["train"], stats)
    n_base_rare = int((y0 == RARE).sum())

    cache = DATA_DIR / f"exp_rare_{args.rare_cache}.pt"
    if not cache.exists():
        log(f"HATA: {cache.name} yok — once exp_rare_class.py calistirin")
        sys.exit(1)
    rare_scen = torch.load(cache, weights_only=False)["scen"]
    Xr, yr, sevr = windows(rare_scen, stats)
    log(f"Taban nadir ornek: {n_base_rare} | havuzdaki ek ornek: {len(Xr)}")

    # Diğer sınıflar sabit kalır; yalnızca nadir sınıfın örnek sayısı değişir.
    keep = y0 != RARE
    X_other, y_other, sev_other = X0[keep], y0[keep], sev0[keep]
    X_rare0, y_rare0, sev_rare0 = X0[~keep], y0[~keep], sev0[~keep]

    targets = [n for n in (12, 24, 48, 72, 96, 132) if n <= n_base_rare + len(Xr)]
    log(f"Olculecek nadir ornek sayilari: {targets}")
    log("")

    curve = {}
    for n_target in targets:
        extra = max(0, n_target - n_base_rare)
        runs = []
        for s in range(args.seeds):
            rng = np.random.default_rng(1000 + s)
            pick = rng.permutation(len(Xr))[:extra]
            X = np.concatenate([X_other, X_rare0, Xr[pick]])
            y = np.concatenate([y_other, y_rare0, yr[pick]])
            sev = np.concatenate([sev_other, sev_rare0, sevr[pick]])

            vcfg = replace(base, seed=base.seed + s)
            vae = train_vae(torch.tensor(X, dtype=torch.float32),
                            torch.tensor(y, dtype=torch.long),
                            torch.tensor(sev, dtype=torch.float32), vcfg)
            gen, _ = generate(vae, RARE, args.n_gen, vcfg,
                              np.random.default_rng(vcfg.seed))
            q = quality_report(gen.numpy(), np.full(args.n_gen, RARE), X, y)
            runs.append(q)

        agg = {k: {"mean": stx.mean([r[k] for r in runs]),
                   "std": (stx.stdev([r[k] for r in runs]) if len(runs) > 1 else 0.0)}
               for k in ("asagi_akis", "cesitlilik", "genel")}
        curve[n_target] = agg
        d = agg["asagi_akis"]
        mark = " >= ESIK" if d["mean"] >= THRESHOLD else ""
        log(f"  n={n_target:3d} ornek -> asagi-akis {d['mean']:.3f}+-{d['std']:.3f} "
            f"| cesitlilik {agg['cesitlilik']['mean']:.3f} "
            f"| genel {agg['genel']['mean']:.3f}{mark}")

    # eşiği ilk aşan nokta
    passing = [n for n in targets if curve[n]["asagi_akis"]["mean"] >= THRESHOLD]
    threshold_n = min(passing) if passing else None

    log("")
    log("=" * 68)
    log(f"VERI-KALITE EGRISI — {FAULT_CLASSES[RARE]} (esik {THRESHOLD})")
    log(f"{'gercek ornek':>13s} {'asagi-akis':>18s} {'cesitlilik':>11s}")
    log("-" * 68)
    for n in targets:
        d, v = curve[n]["asagi_akis"], curve[n]["cesitlilik"]
        bar = "#" * int(d["mean"] * 40)
        log(f"{n:13d} {d['mean']:8.3f}+-{d['std']:.3f} {v['mean']:11.3f}  {bar}")
    log("")
    if threshold_n:
        log(f"SONUC: Uretken artirimin fayda vermeye basladigi esik ~{threshold_n} "
            f"ornek/sinif.")
        log(f"       Bunun altinda (ornegin mevcut {n_base_rare}) uretilen veri "
            f"asagi-akista sansin cevresinde kaliyor.")
    else:
        log("SONUC: Olculen araligin hicbirinde esik asilmadi.")

    (OUT_DIR / "exp_data_curve.json").write_text(
        json.dumps({"threshold": THRESHOLD, "seeds": args.seeds,
                    "epochs": args.epochs, "base_rare": n_base_rare,
                    "threshold_n": threshold_n,
                    "curve": {str(k): v for k, v in curve.items()}},
                   indent=2, ensure_ascii=False), encoding="utf-8")
    log(f"Rapor: {OUT_DIR / 'exp_data_curve.json'}")


if __name__ == "__main__":
    main()
