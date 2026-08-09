"""H1'in "tatlı noktası": üretken artırım nadir sınıfa hangi veri rejiminde yarar?

H1 tam koşuda -2,0 puanla başarısız görünüyor, ama nedeni model değil ÖLÇÜM
TAVANI: nadir sınıf (faz dengesizliği) yalnızca 12 gerçek örnekle bile test
kümesinde F1=1,000 alıyor. Tavandayken artırımın iyileştirecek yeri yoktur;
H1 o kurulumda yanlışlanabilir bile değildir.

Bu script iki eğriyi aynı eksende ölçer:

  (a) TAVAN  — nadir sınıfın gerçek örnek sayısı N iken yalnız-gerçek F1'i.
               N küçüldükçe düşer, yani artırıma yer açılır.
  (b) MOTOR  — aynı N ile eğitilen VAE'nin ürettiği nadir sınıf verisinin
               kalitesi. exp_data_curve.json'a göre N<48'de şansın çevresinde.

H1 ancak ikisinin ÇAKIŞTIĞI aralıkta doğrulanabilir: tavanda boşluk olacak
(a<1,0) VE üretecin öğrenecek kadar verisi olacak. Çakışma yoksa bulgu şudur:
bu sınıf/kurulum için tatlı nokta yoktur ve H1 hedefi ulaşılamazdır.

Her N için iki model eğitilir (yalnız-gerçek / gerçek+sentetik). Sentetik
enjeksiyon YALNIZ nadir sınıfa yapılır ve kalite kapısı uygulanmaz — kapı
kapalıyken fark sıfır çıkardı ve "veri yardım etmiyor" ile "kapı engelledi"
ayırt edilemezdi. Kalite skoru ayrıca kaydedilir, kapının ne diyeceği rapordan
okunur.

Test ve doğrulama bölmeleri her N'de AYNI kalır — karşılaştırma adildir.

Kullanım:
    python scripts/exp_sweet_spot.py                       # tam süpürme
    python scripts/exp_sweet_spot.py --seeds 1 --quick     # hızlı deneme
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
from sentinel.config import (DATA_DIR, OUT_DIR, ModelConfig, TrainConfig,
                             VAEConfig)
from sentinel.data.dataset import build_dataset
from sentinel.evalx.experiments import train_and_eval
from sentinel.faultverse.quality import quality_report
from sentinel.faultverse.vae import generate, train_vae
from sentinel.integrate.inject import hop_neighbors, inject
from sentinel.sim.networks import load_grid
from sentinel.sim.scenarios import silence_solver_noise
from sentinel.sim.sensors import remask

RARE = 4              # faz dengesizliği
H1_TARGET = 5.0       # puan — rapordaki H1 hedefi
QUALITY_GATE = 0.55   # hattın kabul eşiği (VAEConfig.quality_threshold)


def log(m):
    line = f"[{time.strftime('%H:%M:%S')}] {m}"
    try:
        print(line, flush=True)
    except UnicodeEncodeError:
        e = sys.stdout.encoding or "ascii"
        print(line.encode(e, "replace").decode(e), flush=True)


def rare_windows(train_set_scen, stats):
    """Arızalı düğüm pencereleri → VAE girdisi (run_pipeline ile aynı sözleşme)."""
    faulty = [s for s in train_set_scen if s.y_type > 0]
    X = np.stack([
        np.clip((s.X[s.y_bus] - stats.mean[s.y_bus]) / stats.std[s.y_bus], -8, 8)
        for s in faulty])
    y = np.array([s.y_type for s in faulty])
    sev = np.array([s.severity for s in faulty], dtype=np.float32)
    return X, y, sev


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", type=int, default=2,
                    help="her N için tekrar sayısı (eğitim ve örnekleme rastgele)")
    ap.add_argument("--targets", default="3,6,12,24,48,96,132",
                    help="ölçülecek nadir sınıf gerçek örnek sayıları")
    ap.add_argument("--n-gen", type=int, default=120,
                    help="enjekte edilecek sentetik nadir örnek (doz sabit tutulur)")
    ap.add_argument("--sensor-strategy", default="clustered",
                    choices=("random", "clustered", "greedy"))
    ap.add_argument("--rare-cache", type=int, default=120,
                    help="data/exp_rare_<N>.pt havuzu")
    ap.add_argument("--quick", action="store_true",
                    help="az epoch — yalnız akışı denemek için")
    args = ap.parse_args()

    silence_solver_noise()
    mcfg, tcfg, vcfg = ModelConfig(), TrainConfig(), VAEConfig()
    if args.quick:
        tcfg = replace(tcfg, epochs=6)
        vcfg = replace(vcfg, epochs=60)

    grid33 = load_grid("ieee33")

    blob = torch.load(DATA_DIR / "processed.pt", weights_only=False)
    scen = blob["scen"]
    pool_path = DATA_DIR / f"exp_rare_{args.rare_cache}.pt"
    if not pool_path.exists():
        raise SystemExit(
            f"{pool_path.name} yok. Önce:\n"
            f"  python scripts/exp_rare_class.py --n-rare {args.rare_cache}")
    pool = torch.load(pool_path, weights_only=False)["scen"]

    # Sensör yerleşimi: başlık konfigürasyonuyla aynı (planlı/bitişik).
    # Havuz da eğitim bölmesine katılacağı için aynı stratejiyle maskelenir.
    if args.sensor_strategy != "random":
        for split, g in (("train", grid33), ("val", grid33), ("test", grid33)):
            remask(scen[split], g, args.sensor_strategy, seed=11)
        remask(pool, grid33, args.sensor_strategy, seed=11)

    base_train = list(scen["train"])
    base_rare = [s for s in base_train if s.y_type == RARE]
    other = [s for s in base_train if s.y_type != RARE]
    log(f"Taban eğitim: {len(base_train)} senaryo | nadir {len(base_rare)} | "
        f"havuz {len(pool)}")

    # Test/val her N'de sabit — bir kez kurulur.
    targets = [int(t) for t in args.targets.split(",") if t.strip()]
    targets = [n for n in targets if n <= len(base_rare) + len(pool)]
    n_test_rare = sum(1 for s in scen["test"] if s.y_type == RARE)
    log(f"Ölçülecek N: {targets} | test kümesinde nadir örnek: {n_test_rare}")
    log(f"Sentetik doz: her N'de {args.n_gen} nadir örnek (kalite kapısı KAPALI)")
    log("")

    results = {}
    t_start = time.time()
    for n_target in targets:
        runs = []
        for s in range(args.seeds):
            t0 = time.time()
            rng = np.random.default_rng(2000 + s)

            # ---- eğitim bölmesini N nadir örneğe ayarla ----
            if n_target <= len(base_rare):
                idx = rng.permutation(len(base_rare))[:n_target]
                rare_pick = [base_rare[i] for i in idx]
            else:
                extra = n_target - len(base_rare)
                idx = rng.permutation(len(pool))[:extra]
                rare_pick = base_rare + [pool[i] for i in idx]
            train_scen = other + rare_pick

            train_set, stats = build_dataset(train_scen, grid33)
            val_set, _ = build_dataset(scen["val"], grid33, stats)
            test_set, _ = build_dataset(scen["test"], grid33, stats)

            # ---- A) yalnız gerçek ----
            tc = replace(tcfg, seed=tcfg.seed + s)
            _, res_real = train_and_eval(train_set, val_set,
                                         {"test": test_set}, mcfg, tc)
            f1_real = res_real["test"]["per_class_f1"].get(RARE, 0.0)

            # ---- üreteç: aynı N ile eğitilen VAE ----
            X, y, sev = rare_windows(train_scen, stats)
            vc = replace(vcfg, seed=vcfg.seed + s)
            vae = train_vae(torch.tensor(X, dtype=torch.float32),
                            torch.tensor(y, dtype=torch.long),
                            torch.tensor(sev, dtype=torch.float32), vc)
            grng = np.random.default_rng(vc.seed)
            gen_sig, gen_sev = generate(vae, RARE, args.n_gen, vc, grng)
            q = quality_report(gen_sig.numpy(),
                               np.full(args.n_gen, RARE), X, y)

            # ---- B) gerçek + sentetik nadir ----
            healthy = [d for d in train_set
                       if int(d.y_type) == 0 and d.topology == "ieee33"]
            one_hop, two_hop = hop_neighbors(train_set[0].edge_index,
                                             grid33.n_nodes)
            bus_pos = {b: i for i, b in enumerate(grid33.net.bus.index)}
            cand = [bus_pos[b] for b in grid33.candidate_fault_buses()]
            synth = []
            for i in range(len(gen_sig)):
                base = healthy[int(grng.integers(len(healthy)))]
                fb = int(grng.choice(cand))
                synth.append(inject(base, gen_sig[i], fb, RARE,
                                    float(gen_sev[i]), q["genel"],
                                    one_hop, two_hop))
            _, res_aug = train_and_eval(train_set + synth, val_set,
                                        {"test": test_set}, mcfg, tc)
            f1_aug = res_aug["test"]["per_class_f1"].get(RARE, 0.0)

            runs.append({
                "f1_real": f1_real,
                "f1_aug": f1_aug,
                "delta_puan": (f1_aug - f1_real) * 100,
                "tavan_bosluk_puan": (1.0 - f1_real) * 100,
                "kalite_asagi_akis": q["asagi_akis"],
                "kalite_genel": q["genel"],
                "kapidan_gecti": bool(q["genel"] >= QUALITY_GATE),
                "makro_f1_real": res_real["test"]["type_f1_macro"],
                "makro_f1_aug": res_aug["test"]["type_f1_macro"],
            })
            log(f"  N={n_target:3d} tohum {s}: yalniz-gercek F1 {f1_real:.3f} -> "
                f"artirimli {f1_aug:.3f} (delta {runs[-1]['delta_puan']:+.1f} puan) "
                f"| uretec kalite {q['genel']:.3f} "
                f"[{time.time()-t0:.0f} sn]")

        agg = {k: {"mean": stx.mean([r[k] for r in runs]),
                   "std": (stx.stdev([r[k] for r in runs]) if len(runs) > 1 else 0.0)}
               for k in ("f1_real", "f1_aug", "delta_puan", "tavan_bosluk_puan",
                         "kalite_asagi_akis", "kalite_genel",
                         "makro_f1_real", "makro_f1_aug")}
        agg["kapidan_gecen_tohum"] = sum(r["kapidan_gecti"] for r in runs)
        agg["kosular"] = runs
        results[n_target] = agg
        log(f"  N={n_target:3d} OZET: delta {agg['delta_puan']['mean']:+.1f}"
            f"+-{agg['delta_puan']['std']:.1f} puan | tavan boslugu "
            f"{agg['tavan_bosluk_puan']['mean']:.1f} puan")
        log("")

    # ---------------- Özet tablo ve yorum ----------------
    log("=" * 78)
    log(f"H1 TATLI NOKTA SUPURMESI — {FAULT_CLASSES[RARE]} "
        f"(hedef: delta >= {H1_TARGET:.0f} puan)")
    log(f"{'N gercek':>8s} {'yalniz-gercek F1':>17s} {'artirimli F1':>13s} "
        f"{'delta puan':>12s} {'tavan boslugu':>14s} {'kalite':>8s}")
    log("-" * 78)
    for n in targets:
        a = results[n]
        gate = "gecti" if a["kapidan_gecen_tohum"] == args.seeds else \
               ("kismi" if a["kapidan_gecen_tohum"] else "kaldi")
        log(f"{n:8d} {a['f1_real']['mean']:11.3f}+-{a['f1_real']['std']:.3f} "
            f"{a['f1_aug']['mean']:13.3f} "
            f"{a['delta_puan']['mean']:+8.1f}+-{a['delta_puan']['std']:.1f} "
            f"{a['tavan_bosluk_puan']['mean']:14.1f} "
            f"{a['kalite_genel']['mean']:6.3f} {gate}")
    log("")

    # Çakışma analizi: tavanda boşluk VAR mı ve üreteç kapıyı geçiyor mu?
    headroom = [n for n in targets if results[n]["tavan_bosluk_puan"]["mean"] >= H1_TARGET]
    usable = [n for n in targets if results[n]["kapidan_gecen_tohum"] > 0]
    overlap = sorted(set(headroom) & set(usable))
    passing = [n for n in targets if results[n]["delta_puan"]["mean"] >= H1_TARGET]

    log(f"Tavanda >= {H1_TARGET:.0f} puan bosluk olan N: "
        f"{headroom if headroom else 'yok'}")
    log(f"Uretecin kalite kapisini gectigi N: {usable if usable else 'yok'}")
    log(f"Cakisma (H1'in doğrulanabilir olduğu bolge): "
        f"{overlap if overlap else 'YOK'}")
    log("")
    if passing:
        log(f"SONUC: H1 su N degerlerinde DOGRULANDI: {passing}. "
            f"Tatli nokta ~{min(passing)}-{max(passing)} gercek ornek/sinif.")
    elif not overlap:
        log("SONUC: Tatli nokta YOK. Tavanin kirildigi veri rejimi ile uretecin "
            "kullanilabilir hale geldigi rejim CAKISMIYOR: az ornekle siniflandirici "
            "zaten tavanda, cok ornekte de tavanda; arada uretecin ogrenemedigi "
            "bolge var. H1 bu sinif/kurulumda ulasilamaz bir hedeftir — "
            "basarisizlik modelin degil, hipotez tasariminin sonucudur.")
    else:
        log(f"SONUC: H1 hedefi hicbir N'de asilmadi, ama {overlap} bolgesinde "
            f"hem tavan boslugu hem kullanilabilir uretec var — artirim burada "
            f"olculebilir ama yetersiz fayda veriyor.")

    out = OUT_DIR / "exp_sweet_spot.json"
    out.write_text(json.dumps({
        "hedef_puan": H1_TARGET,
        "kalite_kapisi": QUALITY_GATE,
        "seeds": args.seeds,
        "n_gen": args.n_gen,
        "sensor_strategy": args.sensor_strategy,
        "test_nadir_ornek": n_test_rare,
        "tavan_bosluklu_N": headroom,
        "uretec_kullanilabilir_N": usable,
        "cakisma_N": overlap,
        "h1_gecen_N": passing,
        "egri": {str(k): v for k, v in results.items()},
    }, indent=2, ensure_ascii=False), encoding="utf-8")
    log(f"Rapor: {out}  (toplam {(time.time()-t_start)/60:.0f} dk)")


if __name__ == "__main__":
    main()
