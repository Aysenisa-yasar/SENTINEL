"""Sensör yerleşim stratejisi deneyi — aynı bütçe, daha yüksek doğruluk.

Teşhis: 6-fider modeli tam kapsamada %77,8 tam-isabet yapıyor ama %30 kapsamada
%23,5'e düşüyor. Bu script, sensör SAYISINI değiştirmeden yalnızca YERLEŞİMİNİ
değiştirerek düşük bütçede ne kadar doğruluk kazanıldığını ölçer.

Ölçümler senaryolarda tam kayıtlı olduğu için maske yeniden üretmek ucuzdur —
üç fazlı simülasyon tekrarlanmaz.

Kullanım:
    python scripts/exp_sensors.py [--strategies random,clustered,greedy]
                                  [--seeds 42,43,44]
"""
import argparse
import json
import statistics as stx
import sys
import time
from dataclasses import replace
from pathlib import Path

import torch

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from sentinel.config import DATA_DIR, OUT_DIR, ModelConfig, SimConfig, TrainConfig
from sentinel.data.dataset import build_dataset
from sentinel.evalx.experiments import train_and_eval
from sentinel.sim.networks import load_grid
from sentinel.sim.scenarios import silence_solver_noise
from sentinel.sim.sensors import observability_report, remask

VARIANTS = ("synth_t1", "synth_t2", "synth_t3", "synth_t4", "synth_t5", "synth_t6")
KEYS = ("loc_accuracy", "loc_accuracy_hop1", "type_f1_macro",
        "detection_f1", "mean_hop_error")


def log(m):
    line = f"[{time.strftime('%H:%M:%S')}] {m}"
    try:
        print(line, flush=True)
    except UnicodeEncodeError:
        e = sys.stdout.encoding or "ascii"
        print(line.encode(e, "replace").decode(e), flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--strategies", default="random,clustered,greedy")
    ap.add_argument("--seeds", default="42,43,44")
    ap.add_argument("--tag", default="")
    args = ap.parse_args()
    strategies = [s.strip() for s in args.strategies.split(",") if s.strip()]
    seeds = [int(s) for s in args.seeds.split(",")]

    silence_solver_noise()
    scfg, mcfg, tcfg0 = SimConfig(), ModelConfig(), TrainConfig()

    scen = torch.load(DATA_DIR / "processed.pt", weights_only=False)["scen"]
    vcache = DATA_DIR / f"exp_scen_{'-'.join(VARIANTS)}.pt"
    if not vcache.exists():
        log(f"HATA: {vcache.name} yok")
        sys.exit(1)
    vscen = torch.load(vcache, weights_only=False)["scen"]

    g33, gmv = load_grid("ieee33"), load_grid("cigre_mv")
    vgrids = {name: load_grid(name) for name in VARIANTS}

    # gözlenebilirlik ön-raporu: fizik bilgisi ne kadar kullanılabilir?
    log("Geçerli residüel oranı (CIGRE MV — görülmemiş topoloji):")
    obs_rep = {}
    for cov in (0.3, 0.5, 0.7, 1.0):
        rep = observability_report(gmv, cov, seed=7, strategies=strategies)
        obs_rep[f"{cov:.2f}"] = rep
        parts = " | ".join(f"{s} {rep[s]['valid_residual_frac']:.1%}" for s in strategies)
        log(f"  kapsama {cov:.0%}: {parts}")

    results = {}
    for strat in strategies:
        log("=" * 66)
        log(f"STRATEJİ: {strat}")
        # her strateji için senaryoları yeniden maskele (kopya üzerinde)
        # Eğitimde seçilen strateji; DEĞERLENDİRMEDE saha gerçeği: işletmeci
        # ölçüm noktalarını planlı (kümeli) kurar. 'mixed' yalnızca eğitimi
        # çeşitlendirir — test yerleşimi tüm stratejilerde aynı kalır ki
        # karşılaştırma adil olsun.
        eval_strat = "clustered" if strat == "mixed" else strat
        scen_s = {k: remask([__import__("copy").copy(s) for s in v], g33,
                            strat if k in ("train", "val") else eval_strat, seed=11)
                  for k, v in scen.items() if k in ("train", "val", "test")}
        unseen_s = remask([__import__("copy").copy(s) for s in scen["unseen"]],
                          gmv, eval_strat, seed=11)

        train33, st33 = build_dataset(scen_s["train"], g33)
        val33, _ = build_dataset(scen_s["val"], g33, st33)
        test_set, _ = build_dataset(scen_s["test"], g33, st33)
        unseen_set, _ = build_dataset(unseen_s, gmv)

        train_all, val_all = list(train33), list(val33)
        for name in VARIANTS:
            g = vgrids[name]
            vtr = remask([__import__("copy").copy(s) for s in vscen[name + "_train"]],
                         g, strat, seed=11)
            vvl = remask([__import__("copy").copy(s) for s in vscen[name + "_val"]],
                         g, strat, seed=11)
            a, vst = build_dataset(vtr, g)
            b, _ = build_dataset(vvl, g, vst)
            train_all += a
            val_all += b

        runs = []
        for s in seeds:
            t0 = time.time()
            _, res = train_and_eval(train_all, val_all,
                                    {"test": test_set, "unseen": unseen_set},
                                    mcfg, replace(tcfg0, seed=s))
            runs.append(res)
            u = res["unseen"]
            log(f"  seed={s} [{time.time()-t0:.0f}sn] unseen konum "
                f"{u['loc_accuracy']:.3f} | hop1 {u['loc_accuracy_hop1']:.3f} "
                f"| F1 {u['type_f1_macro']:.3f}")

        summary = {}
        for split in ("test", "unseen"):
            summary[split] = {
                k: {"mean": stx.mean([r[split][k] for r in runs]),
                    "std": (stx.stdev([r[split][k] for r in runs]) if len(runs) > 1 else 0.0)}
                for k in KEYS}
        summary["unseen_by_coverage"] = {}
        for c in runs[0]["unseen"]["by_coverage"]:
            vals = [r["unseen"]["by_coverage"][c] for r in runs]
            summary["unseen_by_coverage"][c] = {
                "n": vals[0]["n"],
                "loc_accuracy": stx.mean([v.get("loc_accuracy", 0.0) for v in vals]),
                "loc_accuracy_hop1": stx.mean([v.get("loc_accuracy_hop1", 0.0) for v in vals]),
            }
        results[strat] = {"summary": summary, "runs": runs}

    ref = json.loads((OUT_DIR / "report.json").read_text(encoding="utf-8"))\
        ["ablasyon"]["+ Fizik kaybı"]
    (OUT_DIR / f"exp_sensors{('_'+args.tag) if args.tag else ''}.json").write_text(json.dumps(
        {"strategies": strategies, "seeds": seeds, "observability": obs_rep,
         "results": results, "ref_fizik_kaybi": ref},
        indent=2, ensure_ascii=False), encoding="utf-8")

    log("=" * 66)
    log("ÖZET — görülmemiş topoloji (ortalama ± std, n=%d tohum)" % len(seeds))
    log(f"  {'mevcut site (rastgele, 0 fider)':32s} konum {ref['unseen']['loc_accuracy']:.3f}"
        f"       | hop1 {ref['unseen']['loc_accuracy_hop1']:.3f}")
    for strat in strategies:
        u = results[strat]["summary"]["unseen"]
        log(f"  {('6 fider + %s' % strat):32s} "
            f"konum {u['loc_accuracy']['mean']:.3f}±{u['loc_accuracy']['std']:.3f} "
            f"| hop1 {u['loc_accuracy_hop1']['mean']:.3f}±{u['loc_accuracy_hop1']['std']:.3f} "
            f"| F1 {u['type_f1_macro']['mean']:.3f}")
    log("")
    log("KAPSAMA KIRILIMI (tam isabet):")
    for strat in strategies:
        bc = results[strat]["summary"]["unseen_by_coverage"]
        parts = " | ".join(f"{c} → {bc[c]['loc_accuracy']:.1%}" for c in sorted(bc))
        log(f"  {strat:10s} {parts}")
    log(f"Rapor: exp_sensors{('_'+args.tag) if args.tag else ''}.json")


if __name__ == "__main__":
    main()
