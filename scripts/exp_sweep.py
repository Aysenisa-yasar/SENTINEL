"""Derinlik taraması × çoklu tohum — inductive kazancın gerçek mi gürültü mü olduğunu ölçer.

Deney 3'te gnn_layers 2→4 ile görülmemiş topoloji tam-isabet konumu %33,7→%36,8
çıktı; tek tohumla bu fark gürültü olabilir. Bu script her (katman, tohum) için
aynı veriyi kullanarak eğitir ve ortalama ± standart sapma raporlar (rapor §4.3
metodolojisi). Veri bir kez kurulur, tüm koşular onu paylaşır.

Kullanım:  python scripts/exp_sweep.py [--layers 2,4,6] [--seeds 42,43,44]
"""
import argparse
import json
import statistics as st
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

VARIANTS = ("synth_t1", "synth_t2")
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
    ap.add_argument("--layers", default="2,4,6")
    ap.add_argument("--seeds", default="42,43,44")
    ap.add_argument("--variants", default=",".join(VARIANTS))
    ap.add_argument("--tag", default="")
    args = ap.parse_args()
    layers = [int(x) for x in args.layers.split(",")]
    seeds = [int(x) for x in args.seeds.split(",")]
    variants = tuple(v.strip() for v in args.variants.split(",") if v.strip())

    silence_solver_noise()
    scfg, mcfg0, tcfg0 = SimConfig(), ModelConfig(), TrainConfig()

    scen = torch.load(DATA_DIR / "processed.pt", weights_only=False)["scen"]
    vcache = DATA_DIR / f"exp_scen_{'-'.join(variants)}.pt"
    if vcache.exists():
        vscen = torch.load(vcache, weights_only=False)["scen"]
        log(f"Varyant önbelleği: {vcache.name}")
    else:
        from sentinel.sim.scenarios import generate_split
        vscen = {}
        for k, name in enumerate(variants):
            t0 = time.time()
            g = load_grid(name)
            vscen[name + "_train"] = generate_split(
                g, 180, scfg.train_class_weights, scfg, seed=scfg.seed + 100 + k)
            vscen[name + "_val"] = generate_split(
                g, 40, scfg.eval_class_weights, scfg, seed=scfg.seed + 200 + k)
            log(f"  {name}: {len(vscen[name+'_train'])}+{len(vscen[name+'_val'])} "
                f"senaryo ({time.time()-t0:.0f} sn)")
        torch.save({"scen": vscen}, vcache)
        log(f"Varyant senaryoları önbelleğe yazıldı: {vcache.name}")

    g33, gmv = load_grid("ieee33"), load_grid("cigre_mv")
    train33, st33 = build_dataset(scen["train"], g33)
    val33, _ = build_dataset(scen["val"], g33, st33)
    test_set, _ = build_dataset(scen["test"], g33, st33)
    unseen_set, _ = build_dataset(scen["unseen"], gmv)

    train_all, val_all = list(train33), list(val33)
    for name in variants:
        g = load_grid(name)
        vtr, vst = build_dataset(vscen[name + "_train"], g)
        vvl, _ = build_dataset(vscen[name + "_val"], g, vst)
        train_all += vtr
        val_all += vvl
    log(f"Veri hazır: eğitim {len(train_all)}, doğrulama {len(val_all)}, "
        f"test {len(test_set)}, unseen {len(unseen_set)}")

    runs, agg = [], {}
    total = len(layers) * len(seeds)
    i = 0
    for L in layers:
        for s in seeds:
            i += 1
            t0 = time.time()
            mcfg = replace(mcfg0, gnn_layers=L)
            tcfg = replace(tcfg0, seed=s)
            _, res = train_and_eval(train_all, val_all,
                                    {"test": test_set, "unseen": unseen_set},
                                    mcfg, tcfg)
            runs.append({"layers": L, "seed": s, "results": res})
            agg.setdefault(L, []).append(res)
            u = res["unseen"]
            log(f"({i}/{total}) L={L} seed={s} [{time.time()-t0:.0f}sn] "
                f"unseen konum {u['loc_accuracy']:.3f} | hop1 {u['loc_accuracy_hop1']:.3f} "
                f"| F1 {u['type_f1_macro']:.3f}")

    summary = {}
    for L, rs in agg.items():
        summary[L] = {}
        for split in ("test", "unseen"):
            summary[L][split] = {
                k: {"mean": st.mean([r[split][k] for r in rs]),
                    "std": (st.stdev([r[split][k] for r in rs]) if len(rs) > 1 else 0.0)}
                for k in KEYS}

    ref = json.loads((OUT_DIR / "report.json").read_text(encoding="utf-8"))\
        ["ablasyon"]["+ Fizik kaybı"]
    (OUT_DIR / f"exp_sweep{('_'+args.tag) if args.tag else ''}.json").write_text(json.dumps(
        {"variants": list(variants), "seeds": seeds, "layers": layers,
         "runs": runs, "summary": summary, "ref_fizik_kaybi": ref},
        indent=2, ensure_ascii=False), encoding="utf-8")

    log("=" * 70)
    log("ÖZET — görülmemiş topoloji (ortalama ± std, n=%d tohum)" % len(seeds))
    log(f"  {'referans (L=2, varyantsız)':30s} konum {ref['unseen']['loc_accuracy']:.3f}"
        f"        | hop1 {ref['unseen']['loc_accuracy_hop1']:.3f}"
        f"        | F1 {ref['unseen']['type_f1_macro']:.3f}")
    for L in layers:
        u = summary[L]["unseen"]
        log(f"  {('L=%d + sentetik fider' % L):30s} "
            f"konum {u['loc_accuracy']['mean']:.3f}±{u['loc_accuracy']['std']:.3f} "
            f"| hop1 {u['loc_accuracy_hop1']['mean']:.3f}±{u['loc_accuracy_hop1']['std']:.3f} "
            f"| F1 {u['type_f1_macro']['mean']:.3f}±{u['type_f1_macro']['std']:.3f}")
    log(f"Rapor: exp_sweep{('_'+args.tag) if args.tag else ''}.json")


if __name__ == "__main__":
    main()
