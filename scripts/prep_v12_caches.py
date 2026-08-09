"""v12 koşusunun önbelleklerini hazırlar (tekrar simülasyon yapmadan).

İki şey kurulur:

1. data/processed_v12.pt — train/val/test processed.pt'den AYNEN alınır,
   unseen 120'den 600'e çıkarılır (mevcut 120 + exp_scale_unseen_480.pt).
   Gerekçe: eski unseen kümesinde TAM kapsama katmanında yalnız 26 örnek vardı,
   yani çözünürlük ~4,8 puan. 600'de katman ~147 örnek, çözünürlük ~0,7 puan.
   Eğitim bölmeleri değişmediği için önceki koşularla karşılaştırma bozulmaz.

2. data/exp_scen_synth_t1-...-synth_t12.pt — mevcut 6 fiderlik önbellek olduğu
   gibi kullanılır, YALNIZ synth_t7..t12 simüle edilip üzerine eklenir
   (~19 dk yerine ~37 dk'lık tam simülasyondan kaçınılır).

   Senaryo sayıları ve tohumlar run_pipeline.py ile birebir aynı tutulur
   (k = varyantın listedeki sırası): train 180 @ seed+100+k, val 40 @ seed+200+k.
   Böylece önbellek silinip yeniden üretilse aynı veri çıkar.

Kullanım: python scripts/prep_v12_caches.py
"""
import sys
import time
from pathlib import Path

import torch

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from sentinel.config import DATA_DIR, SimConfig
from sentinel.sim.networks import load_grid
from sentinel.sim.scenarios import generate_split, silence_solver_noise

VARIANTS = tuple(f"synth_t{i}" for i in range(1, 13))
OLD_VARIANTS = tuple(f"synth_t{i}" for i in range(1, 7))
CACHE_SCHEMA = 3


def log(m):
    line = f"[{time.strftime('%H:%M:%S')}] {m}"
    try:
        print(line, flush=True)
    except UnicodeEncodeError:
        e = sys.stdout.encoding or "ascii"
        print(line.encode(e, "replace").decode(e), flush=True)


def main():
    silence_solver_noise()
    scfg = SimConfig()

    # ---------- 1. processed_v12.pt ----------
    out1 = DATA_DIR / "processed_v12.pt"
    if out1.exists():
        log(f"{out1.name} zaten var — atlanıyor")
    else:
        scen = torch.load(DATA_DIR / "processed.pt", weights_only=False)["scen"]
        extra_path = DATA_DIR / "exp_scale_unseen_480.pt"
        if not extra_path.exists():
            raise SystemExit(f"{extra_path.name} yok — önce exp_scale_probe.py")
        extra = torch.load(extra_path, weights_only=False)["scen"]
        scen = dict(scen)
        scen["unseen"] = list(scen["unseen"]) + list(extra)
        torch.save({"schema": CACHE_SCHEMA, "scen": scen}, out1)
        log(f"{out1.name}: train {len(scen['train'])} / val {len(scen['val'])} "
            f"/ test {len(scen['test'])} / unseen {len(scen['unseen'])}")

    # ---------- 2. 12 fiderlik varyant önbelleği ----------
    out2 = DATA_DIR / f"exp_scen_{'-'.join(VARIANTS)}.pt"
    if out2.exists():
        log(f"{out2.name} zaten var — atlanıyor")
        return
    old = DATA_DIR / f"exp_scen_{'-'.join(OLD_VARIANTS)}.pt"
    if not old.exists():
        raise SystemExit(f"{old.name} yok — 6 fiderlik önbellek gerekli")
    vscen = dict(torch.load(old, weights_only=False)["scen"])
    log(f"Mevcut 6 fider önbellekten alındı ({len(vscen)} bölme)")

    for k, name in enumerate(VARIANTS):
        if name + "_train" in vscen:
            continue
        g = load_grid(name)
        t0 = time.time()
        # tohumlar run_pipeline.py ile birebir aynı (k = listedeki sıra)
        vscen[name + "_train"] = generate_split(
            g, 180, scfg.train_class_weights, scfg, seed=scfg.seed + 100 + k)
        vscen[name + "_val"] = generate_split(
            g, 40, scfg.eval_class_weights, scfg, seed=scfg.seed + 200 + k)
        log(f"  {name}: {len(vscen[name+'_train'])}+"
            f"{len(vscen[name+'_val'])} senaryo ({time.time()-t0:.0f} sn)")

    torch.save({"scen": vscen}, out2)
    n_tr = sum(len(v) for k, v in vscen.items() if k.endswith("_train"))
    log(f"{out2.name}: {len(VARIANTS)} fider, {n_tr} eğitim senaryosu")


if __name__ == "__main__":
    main()
