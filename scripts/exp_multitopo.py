"""Çoklu-topoloji deneyi — inductive genellemeyi artırma (H2 uzantısı).

Hipotez: Model tek sabit topoloji (IEEE 33) yerine aynı fiderin farklı radyal
konfigürasyonlarıyla (ieee33_v1, ieee33_v2) birlikte eğitilirse, görülmemiş
topolojiye (CIGRE MV) konum genellemesi artar — çünkü model tek graf şeklini
ezberleyemez, arıza fiziğini öğrenmek zorunda kalır.

Deney tek değişkenlidir: model konfigürasyonu ana rapordaki "+ Fizik kaybı"
ile birebir aynıdır; yalnızca eğitim/doğrulama kümesine varyant topolojiler
eklenir. Test (IEEE 33) ve unseen (CIGRE MV) setleri ana koşuyla aynı
önbellekten gelir — sonuçlar report.json ile doğrudan kıyaslanabilir.

Kullanım:
    python scripts/exp_multitopo.py            # tam deney
    python scripts/exp_multitopo.py --quick    # duman testi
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

from sentinel.config import DATA_DIR, OUT_DIR, ModelConfig, SimConfig, TrainConfig
from sentinel.data.dataset import build_dataset
from sentinel.evalx.experiments import train_and_eval
from sentinel.sim.networks import load_grid
from sentinel.sim.scenarios import generate_split, silence_solver_noise

silence_solver_noise()

VARIANTS = ("ieee33_v1", "ieee33_v2")


def log(msg):
    line = f"[{time.strftime('%H:%M:%S')}] {msg}"
    try:
        print(line, flush=True)
    except UnicodeEncodeError:
        enc = sys.stdout.encoding or "ascii"
        print(line.encode(enc, "replace").decode(enc), flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--quick", action="store_true", help="küçük duman testi")
    ap.add_argument("--epochs", type=int, default=None, help="epoch sayısı override")
    ap.add_argument("--tag", default="", help="çıktı dosya adı eki")
    ap.add_argument("--variants", default=",".join(VARIANTS),
                    help="virgülle ayrılmış eğitim varyantları")
    ap.add_argument("--gnn-layers", type=int, default=None,
                    help="GNN katman sayısı override (alıcı alan)")
    args = ap.parse_args()
    variants = tuple(v.strip() for v in args.variants.split(",") if v.strip())

    scfg, mcfg, tcfg = SimConfig(), ModelConfig(), TrainConfig()
    n_tr, n_val = (40, 16) if args.quick else (180, 40)
    if args.quick:
        tcfg = replace(tcfg, epochs=6)
    if args.epochs:
        tcfg = replace(tcfg, epochs=args.epochs)
    if args.gnn_layers:
        mcfg = replace(mcfg, gnn_layers=args.gnn_layers)

    # ---- ana koşunun önbelleği (ieee33 train/val/test + cigre unseen) ----
    cache = DATA_DIR / ("processed_quick.pt" if args.quick else "processed.pt")
    if not cache.exists():
        log(f"HATA: {cache} yok — önce run_pipeline.py çalıştırılmalı")
        sys.exit(1)
    blob = torch.load(cache, weights_only=False)
    if blob.get("schema") != 3:
        log("HATA: önbellek şeması 3 değil")
        sys.exit(1)
    scen = blob["scen"]
    log(f"Önbellek yüklendi: {cache.name} "
        f"({ {k: len(v) for k, v in scen.items()} })")

    grid33 = load_grid("ieee33")
    grid_mv = load_grid("cigre_mv")

    # ---- varyant senaryoları (varyant setine özel önbellek) ----
    vkey = "-".join(variants) + ("_quick" if args.quick else "")
    vcache = DATA_DIR / f"exp_scen_{vkey}.pt"
    vgrids = {}
    if vcache.exists():
        vscen = torch.load(vcache, weights_only=False)["scen"]
        for name in variants:
            vgrids[name] = load_grid(name)
        log(f"Varyant önbelleği yüklendi: {vcache.name}")
    else:
        vscen = {}
        for k, name in enumerate(variants):
            t0 = time.time()
            g = load_grid(name)
            vgrids[name] = g
            vscen[name + "_train"] = generate_split(
                g, n_tr, scfg.train_class_weights, scfg, seed=scfg.seed + 100 + k)
            vscen[name + "_val"] = generate_split(
                g, n_val, scfg.eval_class_weights, scfg, seed=scfg.seed + 200 + k)
            log(f"  {name}: {len(vscen[name+'_train'])}+{len(vscen[name+'_val'])} "
                f"senaryo ({time.time() - t0:.0f} sn)")
        torch.save({"scen": vscen}, vcache)
        log(f"Varyant senaryoları önbelleğe yazıldı: {vcache}")

    # ---- veri setleri (veri sözleşmesi: şebeke başına kendi sağlıklı normali) ----
    train33, stats33 = build_dataset(scen["train"], grid33)
    val33, _ = build_dataset(scen["val"], grid33, stats33)
    test_set, _ = build_dataset(scen["test"], grid33, stats33)
    unseen_set, _ = build_dataset(scen["unseen"], grid_mv)

    train_all = list(train33)
    val_all = list(val33)
    for name in variants:
        vtr, vstats = build_dataset(vscen[name + "_train"], vgrids[name])
        vvl, _ = build_dataset(vscen[name + "_val"], vgrids[name], vstats)
        train_all += vtr
        val_all += vvl
    log(f"Eğitim {len(train_all)} örnek ({len(train33)} ieee33 + "
        f"{len(train_all) - len(train33)} varyant), doğrulama {len(val_all)}")

    # ---- eğitim + değerlendirme ('+ Fizik kaybı' konfigürasyonu) ----
    log("Model eğitiliyor (çoklu-topoloji, fizik-bilgili)…")
    t0 = time.time()
    _, res = train_and_eval(train_all, val_all,
                            {"test": test_set, "unseen": unseen_set},
                            mcfg, tcfg, verbose=True)
    log(f"Eğitim + değerlendirme: {time.time() - t0:.0f} sn")

    # ---- referansla kıyas ve çıktı ----
    ref_path = OUT_DIR / "report.json"
    ref = None
    if ref_path.exists():
        ref = json.loads(ref_path.read_text(encoding="utf-8"))["ablasyon"].get(
            "+ Fizik kaybı")

    out = {
        "exp": "multi_topology" + (("_" + args.tag) if args.tag else ""),
        "variants": list(variants),
        "n_train": len(train_all),
        "n_val": len(val_all),
        "epochs": tcfg.epochs,
        "gnn_layers": mcfg.gnn_layers,
        "model_cfg": "+ Fizik kaybı (rapor ile aynı)",
        "results": res,
        "ref_fizik_kaybi": ref,
    }
    suffix = ("_" + args.tag) if args.tag else ""
    (OUT_DIR / f"exp_multitopo{suffix}.json").write_text(
        json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")

    log("=" * 64)
    log("SONUÇ (önceki = raporun '+ Fizik kaybı' satırı)")
    for split in ("test", "unseen"):
        r = res[split]
        line = (f"  {split:6s} konum {r['loc_accuracy']:.3f} | "
                f"hop1 {r['loc_accuracy_hop1']:.3f} | "
                f"F1 {r['type_f1_macro']:.3f} | hop {r['mean_hop_error']:.2f}")
        if ref:
            line += (f"   [önce: konum {ref[split]['loc_accuracy']:.3f}, "
                     f"hop1 {ref[split]['loc_accuracy_hop1']:.3f}]")
        log(line)
    log(f"Rapor: {OUT_DIR / 'exp_multitopo.json'}")


if __name__ == "__main__":
    main()
