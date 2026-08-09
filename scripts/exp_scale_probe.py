"""Ölçek eğim sondajı: senaryo sayısını artırmak görülmemiş topolojide işe yarıyor mu?

Karar sorusu: büyük koşuyu kaç senaryoyla yapmalı? 12.000 senaryoluk koşu ~6,3
saat sürüyor ve faydası ÖLÇÜLMEDİ. Elimizdeki kanıt darboğazın senaryo sayısı
değil sensör kapsaması olduğunu söylüyor (tam kapsamada %81, %30-50 kapsamada
%14-21 — Kirchhoff residüeli komşuluk eksikse hesaplanamıyor). Bu script eğimi
ucuza ölçer ve büyük koşunun boyutunu tahminle değil ölçümle seçtirir.

Tasarım:
  - n_train 400 -> 800 -> 1600 (İÇ İÇE altkümeler: gerçek bir eğri, farklı
    kümelerin gürültüsü değil). Varyant fiderler 6'da SABİT — bu deney senaryo
    sayısını izole eder, topoloji çeşitliliğini değil.
  - Her boyutta ablasyon merdiveni yerine TEK model (fizik kaybı, hattın
    referans konfigürasyonu) eğitilir. Sorumuz eğim, ablasyon değil.
  - unseen kümesi 120'den 600'e çıkarılır: mevcut kümede tam kapsama katmanında
    yalnız ~26 örnek var, yani çözünürlük ~4,8 puan — aradığımız 3 puanlık farkı
    ölçemez. 600'de katman ~150 örneğe çıkar, çözünürlük ~1 puana iner.

Okunuşu: TOPLU unseen doğruluğu değil, KAPSAMA-KATMANLI değerler bakılır.
Tam kapsama (1.00) katmanı 400->1600 arasında düzse, daha çok senaryo almaz;
bütçe varyant fider sayısına kaydırılmalıdır.

Kullanım:
    python scripts/exp_scale_probe.py
    python scripts/exp_scale_probe.py --sizes 400,800,1600 --seeds 2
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

from sentinel.config import (DATA_DIR, OUT_DIR, ModelConfig, SimConfig,
                             TrainConfig)
from sentinel.data.dataset import build_dataset
from sentinel.evalx.experiments import train_and_eval
from sentinel.sim.networks import load_grid
from sentinel.sim.scenarios import generate_split, silence_solver_noise
from sentinel.sim.sensors import remask

VARIANTS = ("synth_t1", "synth_t2", "synth_t3", "synth_t4", "synth_t5",
            "synth_t6")


def log(m):
    line = f"[{time.strftime('%H:%M:%S')}] {m}"
    try:
        print(line, flush=True)
    except UnicodeEncodeError:
        e = sys.stdout.encoding or "ascii"
        print(line.encode(e, "replace").decode(e), flush=True)


def sim_pool(cache: Path, grid, count: int, weights, scfg, seed: int, label: str):
    """Ek senaryo havuzu (önbellekli) — pahalı simülasyon bir kez yapılır."""
    if cache.exists():
        pool = torch.load(cache, weights_only=False)["scen"]
        log(f"{label} önbellekten: {cache.name} ({len(pool)} senaryo)")
        return pool
    log(f"{label}: {count} senaryo simüle ediliyor…")
    t0 = time.time()
    pool = generate_split(grid, count, weights, scfg, seed=seed)
    torch.save({"scen": pool}, cache)
    log(f"  {len(pool)} senaryo ({time.time()-t0:.0f} sn) -> {cache.name}")
    return pool


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sizes", default="400,800,1600",
                    help="ölçülecek n_train değerleri (iç içe altkümeler)")
    ap.add_argument("--seeds", type=int, default=2)
    ap.add_argument("--n-unseen", type=int, default=600,
                    help="görülmemiş topoloji değerlendirme kümesi boyutu")
    ap.add_argument("--sensor-strategy", default="clustered",
                    choices=("random", "clustered", "greedy"))
    ap.add_argument("--quick", action="store_true")
    args = ap.parse_args()

    silence_solver_noise()
    scfg, mcfg, tcfg = SimConfig(), ModelConfig(), TrainConfig()
    if args.quick:
        tcfg = replace(tcfg, epochs=4)

    sizes = sorted(int(s) for s in args.sizes.split(",") if s.strip())
    grid33, grid_mv = load_grid("ieee33"), load_grid("cigre_mv")

    scen = torch.load(DATA_DIR / "processed.pt", weights_only=False)["scen"]
    base_train = list(scen["train"])
    log(f"Taban eğitim havuzu: {len(base_train)} senaryo")

    # ---- ek eğitim senaryoları (en büyük boyuta kadar) ----
    need = max(sizes) - len(base_train)
    extra_train = []
    if need > 0:
        extra_train = sim_pool(
            DATA_DIR / f"exp_scale_train_{need}.pt", grid33, need,
            scfg.train_class_weights, scfg, scfg.seed + 700, "Ek eğitim havuzu")
    pool = base_train + list(extra_train)
    if len(pool) < max(sizes):
        raise SystemExit(f"havuz yetersiz: {len(pool)} < {max(sizes)}")

    # ---- büyütülmüş unseen kümesi ----
    unseen = list(scen["unseen"])
    need_u = args.n_unseen - len(unseen)
    if need_u > 0:
        unseen += list(sim_pool(
            DATA_DIR / f"exp_scale_unseen_{need_u}.pt", grid_mv, need_u,
            scfg.eval_class_weights, scfg, scfg.seed + 800, "Ek unseen havuzu"))
    log(f"Değerlendirme: test {len(scen['test'])} | unseen {len(unseen)}")

    # ---- sensör yerleşimi (başlık konfigürasyonuyla aynı) ----
    if args.sensor_strategy != "random":
        remask(pool, grid33, args.sensor_strategy, seed=11)
        remask(scen["val"], grid33, args.sensor_strategy, seed=11)
        remask(scen["test"], grid33, args.sensor_strategy, seed=11)
        remask(unseen, grid_mv, args.sensor_strategy, seed=11)

    # ---- varyant fiderler: 6'da SABİT (bu deneyin kontrol değişkeni) ----
    vcache = DATA_DIR / f"exp_scen_{'-'.join(VARIANTS)}.pt"
    if not vcache.exists():
        raise SystemExit(f"{vcache.name} yok — önce varyantlı bir koşu yapın")
    vscen = torch.load(vcache, weights_only=False)["scen"]
    vgrids = {n: load_grid(n) for n in VARIANTS}
    if args.sensor_strategy != "random":
        for n in VARIANTS:
            remask(vscen[n + "_train"], vgrids[n], args.sensor_strategy, seed=11)
            remask(vscen[n + "_val"], vgrids[n], args.sensor_strategy, seed=11)
    n_var = sum(len(vscen[n + "_train"]) for n in VARIANTS)
    log(f"Varyant fider: {len(VARIANTS)} şebeke, {n_var} eğitim örneği (SABİT)")
    log("")

    # ---- değerlendirme setleri bir kez kurulur (her boyutta AYNI) ----
    results = {}
    t_start = time.time()
    for n_train in sizes:
        runs = []
        for s in range(args.seeds):
            t0 = time.time()
            train_scen = pool[:n_train]          # iç içe altküme
            train_set, stats = build_dataset(train_scen, grid33)
            val_set, _ = build_dataset(scen["val"], grid33, stats)
            test_set, _ = build_dataset(scen["test"], grid33, stats)
            unseen_set, _ = build_dataset(unseen, grid_mv)   # kendi normali

            for name in VARIANTS:
                g = vgrids[name]
                vtr, vst = build_dataset(vscen[name + "_train"], g)
                vvl, _ = build_dataset(vscen[name + "_val"], g, vst)
                train_set += vtr
                val_set += vvl

            tc = replace(tcfg, seed=tcfg.seed + s)
            _, res = train_and_eval(train_set, val_set,
                                    {"test": test_set, "unseen": unseen_set},
                                    mcfg, tc)
            cov = res["unseen"]["by_coverage"]
            full = cov.get("1.00", {})
            runs.append({
                "n_egitim_ornegi": len(train_set),
                "unseen_toplu": res["unseen"]["loc_accuracy"],
                "unseen_hop1": res["unseen"]["loc_accuracy_hop1"],
                "unseen_tam_kapsama": full.get("loc_accuracy"),
                "unseen_tam_kapsama_hop1": full.get("loc_accuracy_hop1"),
                "unseen_tam_kapsama_n": full.get("n"),
                "test_loc": res["test"]["loc_accuracy"],
                "test_type_f1": res["test"]["type_f1_macro"],
                "kapsama_katmanlari": {k: v.get("loc_accuracy")
                                       for k, v in cov.items()},
            })
            log(f"  n={n_train:5d} tohum {s}: tam kapsama "
                f"{full.get('loc_accuracy', float('nan')):.3f} "
                f"(n={full.get('n')}) | toplu {res['unseen']['loc_accuracy']:.3f} "
                f"| test {res['test']['loc_accuracy']:.3f} "
                f"[{time.time()-t0:.0f} sn]")

        keys = ("unseen_toplu", "unseen_hop1", "unseen_tam_kapsama",
                "unseen_tam_kapsama_hop1", "test_loc", "test_type_f1")
        agg = {k: {"mean": stx.mean([r[k] for r in runs]),
                   "std": (stx.stdev([r[k] for r in runs]) if len(runs) > 1
                           else 0.0)}
               for k in keys if runs[0][k] is not None}
        agg["kosular"] = runs
        agg["n_egitim_ornegi"] = runs[0]["n_egitim_ornegi"]
        results[n_train] = agg
        log(f"  n={n_train:5d} OZET: tam kapsama "
            f"{agg['unseen_tam_kapsama']['mean']:.3f}"
            f"+-{agg['unseen_tam_kapsama']['std']:.3f}")
        log("")

    # ---------------- Özet ve karar ----------------
    log("=" * 76)
    log("OLCEK EGIM SONDAJI — varyant fider sayisi SABIT (6)")
    log(f"{'n_train':>8s} {'toplam ornek':>13s} {'unseen TAM kapsama':>20s} "
        f"{'unseen toplu':>13s} {'test loc':>10s}")
    log("-" * 76)
    for n in sizes:
        a = results[n]
        log(f"{n:8d} {a['n_egitim_ornegi']:13d} "
            f"{a['unseen_tam_kapsama']['mean']:13.3f}"
            f"+-{a['unseen_tam_kapsama']['std']:.3f} "
            f"{a['unseen_toplu']['mean']:13.3f} "
            f"{a['test_loc']['mean']:10.3f}")
    log("")

    lo, hi = sizes[0], sizes[-1]
    slope = (results[hi]["unseen_tam_kapsama"]["mean"] -
             results[lo]["unseen_tam_kapsama"]["mean"]) * 100
    noise = max(results[lo]["unseen_tam_kapsama"]["std"],
                results[hi]["unseen_tam_kapsama"]["std"]) * 100
    log(f"Egim (tam kapsama, {lo} -> {hi}): {slope:+.1f} puan "
        f"| tohum gurultusu +-{noise:.1f} puan")
    log("")
    if slope >= 3.0 and slope > 2 * noise:
        rec = (f"Egri CANLI. {hi}'den yukari cikmak mantikli; bir sonraki adim "
               f"{hi*2} senaryo ile egimin devam edip etmedigini olcmek.")
    elif slope <= noise:
        rec = (f"Egri DUZ ({slope:+.1f} puan, gurultu +-{noise:.1f}). Daha cok "
               f"senaryo almiyor: {lo}-{hi} araliginda kalin ve butceyi VARYANT "
               f"FIDER sayisina kaydirin (olculmus kazanc orada).")
    else:
        rec = (f"Egim zayif ({slope:+.1f} puan, gurultu +-{noise:.1f}). {hi} "
               f"makul bir durak; 12k'nin ek maliyeti bu egimle karsilanmiyor.")
    log(f"KARAR: {rec}")

    out = OUT_DIR / "exp_scale_probe.json"
    out.write_text(json.dumps({
        "sizes": sizes,
        "seeds": args.seeds,
        "n_unseen": len(unseen),
        "varyant_sayisi": len(VARIANTS),
        "varyant_egitim_ornegi": n_var,
        "sensor_strategy": args.sensor_strategy,
        "egim_tam_kapsama_puan": round(slope, 1),
        "tohum_gurultusu_puan": round(noise, 1),
        "karar": rec,
        "egri": {str(k): v for k, v in results.items()},
    }, indent=2, ensure_ascii=False), encoding="utf-8")
    log(f"Rapor: {out}  (toplam {(time.time()-t_start)/60:.0f} dk)")


if __name__ == "__main__":
    main()
