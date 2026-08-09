"""SENTINEL uçtan uca hattı (rapor §7 'Uçtan uca akış').

Simüle şebeke → FaultVerse ile nadir arıza sinyali üretimi ve kalite doğrulaması
→ sinyallerin graf düğümlerine enjeksiyonu → TopoFault ile fizik-bilgili
konumlandırma → belirsizlik → ablasyon/TSTR/inductive değerlendirme → rapor.

Kullanım:
    python scripts/run_pipeline.py            # tam koşu
    python scripts/run_pipeline.py --quick    # hızlı duman testi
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
from sentinel.config import (DATA_DIR, OUT_DIR, ModelConfig, SimConfig,
                             TrainConfig, VAEConfig)
from sentinel.data.dataset import build_dataset
from sentinel.evalx.experiments import train_and_eval
from sentinel.evalx.figures import (fig_ablation, fig_coverage,
                                    fig_demo_network, fig_inductive,
                                    fig_per_class_f1, fig_quality)
from sentinel.evalx.metrics import evaluate
from sentinel.faultverse.quality import quality_report
from sentinel.faultverse.vae import generate, train_vae
from sentinel.integrate.inject import hop_neighbors, inject
from sentinel.integrate.loop import generation_quota
from sentinel.sim.networks import load_grid
from sentinel.sim.scenarios import generate_split, silence_solver_noise
from sentinel.sim.sensors import remask

silence_solver_noise()   # üç fazlı çözümde uyarı üretimi 3 kat yavaşlatıyor
from sentinel.topofault.train import predict, predict_with_uncertainty


def log(msg):
    line = f"[{time.strftime('%H:%M:%S')}] {msg}"
    try:
        print(line, flush=True)
    except UnicodeEncodeError:
        # Windows cp1254 konsolu bazı karakterleri (→, ✓ …) kodlayamaz
        enc = sys.stdout.encoding or "ascii"
        print(line.encode(enc, "replace").decode(enc), flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--quick", action="store_true", help="küçük duman testi")
    ap.add_argument("--reuse-data", action="store_true",
                    help="data/processed.pt varsa simülasyonu atla")
    ap.add_argument("--variants", default="",
                    help="eğitime eklenecek sentetik trafolu fiderler "
                         "(ör. synth_t1,...,synth_t6) — inductive genelleme için")
    ap.add_argument("--sensor-strategy", default="random",
                    choices=("random", "clustered", "greedy", "mixed"),
                    help="sensör yerleşimi; değerlendirmede saha gerçeği "
                         "(planlı=clustered) uygulanır")
    ap.add_argument("--n-train", type=int, default=0, help="eğitim senaryo sayısı")
    ap.add_argument("--n-val", type=int, default=0, help="doğrulama senaryo sayısı")
    ap.add_argument("--n-test", type=int, default=0, help="test senaryo sayısı")
    ap.add_argument("--n-unseen", type=int, default=0,
                    help="görülmemiş topoloji senaryo sayısı")
    ap.add_argument("--cache-tag", default="",
                    help="ayrı bir önbellek dosyası kullan (ör. 12k) — mevcut "
                         "processed.pt üzerine yazılmaz")
    ap.add_argument("--batch-size", type=int, default=0,
                    help="eğitim batch boyutu (bellek sıkışırsa düşürün)")
    ap.add_argument("--extra-rare", type=int, default=0,
                    help="EĞİTİME eklenecek ek nadir sınıf senaryosu. Ölçüldü "
                         "(outputs/exp_data_curve.json): üretken artırım sınıf "
                         "başına ~48 gerçek örnekten sonra fayda veriyor; "
                         "varsayılan kurulumda nadir sınıfta yalnızca 12 var. "
                         "Test/unseen bölmeleri değişmez — karşılaştırma adil kalır.")
    args = ap.parse_args()
    variants = tuple(v.strip() for v in args.variants.split(",") if v.strip())

    scfg, mcfg, tcfg, vcfg = SimConfig(), ModelConfig(), TrainConfig(), VAEConfig()
    if args.quick:
        scfg = replace(scfg, n_train=60, n_val=30, n_test=40, n_unseen=30)
        tcfg = replace(tcfg, epochs=6)
        vcfg = replace(vcfg, epochs=60, n_generate_per_class=20)
    # Ölçek geçersiz kılmaları (büyük koşular için)
    overrides = {k: v for k, v in (("n_train", args.n_train), ("n_val", args.n_val),
                                   ("n_test", args.n_test), ("n_unseen", args.n_unseen))
                 if v > 0}
    if overrides:
        scfg = replace(scfg, **overrides)
        log(f"Senaryo sayıları: train {scfg.n_train} / val {scfg.n_val} / "
            f"test {scfg.n_test} / unseen {scfg.n_unseen} "
            f"(toplam {scfg.n_train + scfg.n_val + scfg.n_test + scfg.n_unseen})")
    if args.batch_size > 0:
        tcfg = replace(tcfg, batch_size=args.batch_size)
        log(f"Batch boyutu: {tcfg.batch_size}")

    OUT_DIR.mkdir(exist_ok=True)
    DATA_DIR.mkdir(exist_ok=True)
    fig_dir = OUT_DIR / "figures"
    fig_dir.mkdir(exist_ok=True)

    # ---------------- 1. Simülasyon ----------------
    log("Şebekeler yükleniyor (IEEE 33-bus eğitim, CIGRE MV görülmemiş)…")
    grid33 = load_grid("ieee33")
    grid_mv = load_grid("cigre_mv")

    CACHE_SCHEMA = 3  # 3: üç fazlı dengesiz (6 kanal), 2: sensör maskeli tek faz
    # cache-tag verilirse ayrı dosya kullanılır; büyük koşu mevcut önbelleği ezmez
    cache = DATA_DIR / (f"processed_{args.cache_tag}.pt" if args.cache_tag
                        else ("processed_quick.pt" if args.quick else "processed.pt"))
    scen = None
    if args.reuse_data and cache.exists():
        blob = torch.load(cache, weights_only=False)
        if blob.get("schema") == CACHE_SCHEMA:
            log(f"Önbellekten yükleniyor: {cache}")
            scen = blob["scen"]
        else:
            log(f"UYARI: {cache.name} eski şemadan (sensör maskesi yok) — "
                f"önbellek YOK SAYILIYOR, yeniden simüle edilecek")
    if scen is None:
        log(f"Senaryolar simüle ediliyor "
            f"(train {scfg.n_train} / val {scfg.n_val} / test {scfg.n_test} "
            f"/ unseen {scfg.n_unseen})… üç fazlı çözüm, paralel")
        t0 = time.time()
        scen = {}
        for split, grid_, count, wts, sd in [
                ("train", grid33, scfg.n_train, scfg.train_class_weights, scfg.seed),
                ("val", grid33, scfg.n_val, scfg.eval_class_weights, scfg.seed + 1),
                ("test", grid33, scfg.n_test, scfg.eval_class_weights, scfg.seed + 2),
                ("unseen", grid_mv, scfg.n_unseen, scfg.eval_class_weights, scfg.seed + 3)]:
            ts = time.time()
            scen[split] = generate_split(grid_, count, wts, scfg, seed=sd)
            log(f"  {split}: {len(scen[split])}/{count} senaryo "
                f"({time.time() - ts:.0f} sn)")
        torch.save({"schema": CACHE_SCHEMA, "scen": scen}, cache)
        log(f"Simülasyon bitti ({time.time() - t0:.0f} sn). Önbellek: {cache}")

    # ---- 1a. Nadir sınıf takviyesi (yalnızca EĞİTİM bölmesine) ----
    if args.extra_rare:
        rare_cache = DATA_DIR / f"exp_rare_{args.extra_rare}.pt"
        if not rare_cache.exists():
            candidates = sorted(DATA_DIR.glob("exp_rare_*.pt"))
            if not candidates:
                raise SystemExit(
                    f"{rare_cache.name} yok. Önce şunu çalıştırın:\n"
                    f"  python scripts/exp_rare_class.py --n-rare {args.extra_rare}")
            rare_cache = candidates[-1]
        pool = torch.load(rare_cache, weights_only=False)["scen"]
        take = pool[:args.extra_rare]
        scen["train"] = list(scen["train"]) + list(take)
        log(f"Nadir sınıf takviyesi: {rare_cache.name} içinden {len(take)} senaryo "
            f"EĞİTİM bölmesine eklendi (test/unseen değişmedi)")

    for k, v in scen.items():
        counts = np.bincount([s.y_type for s in v], minlength=5)
        log(f"  {k}: {len(v)} senaryo, sınıf dağılımı {counts.tolist()}")

    # ---------------- 1b. Sensör yerleşimi ve topoloji çeşitliliği ----------
    # Ölçüldü (outputs/exp_sensors.json): sensörler rastgele serpildiğinde
    # Kirchhoff residüeli %50 kapsamada düğümlerin yalnız %16'sında
    # hesaplanabiliyor; bitişik (planlı) yerleşimde %38'inde. Fizik bilgisi
    # ancak ölçüm komşuluğu bütünse devreye girer. Saha pratiği de böyledir:
    # işletmeci ölçüm noktalarını fider fider devreye alır.
    eval_strategy = "clustered" if args.sensor_strategy == "mixed" \
        else args.sensor_strategy
    if args.sensor_strategy != "random":
        log(f"Sensör yerleşimi uygulanıyor — eğitim: {args.sensor_strategy}, "
            f"değerlendirme: {eval_strategy}")
        remask(scen["train"], grid33, args.sensor_strategy, seed=11)
        remask(scen["val"], grid33, args.sensor_strategy, seed=11)
        remask(scen["test"], grid33, eval_strategy, seed=11)
        remask(scen["unseen"], grid_mv, eval_strategy, seed=11)

    vscen, vgrids = {}, {}
    if variants:
        vcache = DATA_DIR / f"exp_scen_{'-'.join(variants)}.pt"
        if vcache.exists():
            vscen = torch.load(vcache, weights_only=False)["scen"]
            log(f"Varyant fider önbelleği: {vcache.name}")
        else:
            log(f"Varyant fiderler simüle ediliyor ({len(variants)} şebeke)…")
            for k, name in enumerate(variants):
                g = load_grid(name)
                ts = time.time()
                vscen[name + "_train"] = generate_split(
                    g, 180, scfg.train_class_weights, scfg, seed=scfg.seed + 100 + k)
                vscen[name + "_val"] = generate_split(
                    g, 40, scfg.eval_class_weights, scfg, seed=scfg.seed + 200 + k)
                log(f"  {name}: {len(vscen[name+'_train'])}+"
                    f"{len(vscen[name+'_val'])} senaryo ({time.time()-ts:.0f} sn)")
            torch.save({"scen": vscen}, vcache)
        for name in variants:
            vgrids[name] = load_grid(name)
            if args.sensor_strategy != "random":
                remask(vscen[name + "_train"], vgrids[name],
                       args.sensor_strategy, seed=11)
                remask(vscen[name + "_val"], vgrids[name],
                       args.sensor_strategy, seed=11)

    # ---------------- 2. Graf veri seti (veri sözleşmesi) ----------------
    train_set, stats33 = build_dataset(scen["train"], grid33)
    val_set, _ = build_dataset(scen["val"], grid33, stats33)
    test_set, _ = build_dataset(scen["test"], grid33, stats33)
    unseen_set, _ = build_dataset(scen["unseen"], grid_mv)  # kendi sağlıklı normali
    eval_sets = {"test": test_set, "unseen": unseen_set}

    # Varyant fiderler eğitim/doğrulama setinin SONUNA eklenir: train_set[0]
    # IEEE 33 kalmalı (enjeksiyon hattı onun edge_index'ini kullanır).
    n_base_train = len(train_set)
    for name in variants:
        g = vgrids[name]
        vtr, vst = build_dataset(vscen[name + "_train"], g)
        vvl, _ = build_dataset(vscen[name + "_val"], g, vst)
        train_set += vtr
        val_set += vvl
    if variants:
        log(f"Eğitim seti: {n_base_train} IEEE33 + "
            f"{len(train_set)-n_base_train} varyant = {len(train_set)} örnek")

    # ---------------- 3. Ablasyon merdiveni (gerçek veriyle) ----------------
    ablation = {}
    log("Ablasyon 1/4 — baseline GNN (zamansal yok, fizik yok)…")
    _, ablation["Baseline GNN"] = train_and_eval(
        train_set, val_set, eval_sets,
        replace(mcfg, temporal=False, physics_weight=0.0,
                use_residual_input=False), tcfg)
    log("Ablasyon 2/4 — + uzay-zamansal (GRU)…")
    _, ablation["+ Uzay-zamansal"] = train_and_eval(
        train_set, val_set, eval_sets,
        replace(mcfg, temporal=True, physics_weight=0.0,
                use_residual_input=False), tcfg)
    log("Ablasyon 3/4 — + fizik-bilgili kayıp (PINN)…")
    model_phys, ablation["+ Fizik kaybı"] = train_and_eval(
        train_set, val_set, eval_sets, mcfg, tcfg)

    # ---------------- 4. Kapalı döngü: geri besleme → FaultVerse ----------------
    log("Kapalı döngü: doğrulama F1'inden üretim kotası çıkarılıyor…")
    # Kota, ana şebekedeki (IEEE 33) sınıf başarısından çıkarılır: predict/evaluate
    # tek topoloji varsayar (loc_probs boyutu düğüm sayısına bağlıdır) ve kapalı
    # döngünün referansı ana fiderdir.
    val_base = [s for s in val_set if s.topology == "ieee33"]
    val_metrics = evaluate(predict(model_phys, val_base), val_base)
    quota = generation_quota(val_metrics["per_class_f1"],
                             total=vcfg.n_generate_per_class * 4)
    log(f"  sınıf kotaları (zayıf sınıfa daha çok): "
        f"{ {FAULT_CLASSES[c]: n for c, n in quota.items()} }")

    log("FaultVerse VAE eğitiliyor (gerçek arızalı düğüm pencereleri)…")
    # FaultVerse veri motorudur: simülatör düzeyinde çalışır ve arıza imzasını
    # HAM (maskesiz) pencereden öğrenir — sensör maskesi sahadaki TopoFault'un
    # kısıtıdır, veri motorunun değil. (Maskeli pencereyle eğitim nadir sınıfı
    # açlığa düşürürdü: y_bus maskeli örneğin penceresi bilgisiz kalır.)
    faulty_sc = [s for s in scen["train"] if s.y_type > 0]
    counts = np.bincount([s.y_type for s in faulty_sc], minlength=5)
    log(f"  sınıf başına gerçek arıza penceresi: {counts[1:].tolist()}")
    sig_np = np.stack([
        np.clip((s.X[s.y_bus] - stats33.mean[s.y_bus]) / stats33.std[s.y_bus], -8, 8)
        for s in faulty_sc])
    signals = torch.tensor(sig_np, dtype=torch.float32)
    y_types = torch.tensor([s.y_type for s in faulty_sc])
    sevs = torch.tensor([s.severity for s in faulty_sc], dtype=torch.float32)
    vae = train_vae(signals, y_types, sevs, vcfg)

    log("Sentetik sinyaller üretiliyor ve 5 boyutlu kaliteyle doğrulanıyor…")
    rng = np.random.default_rng(vcfg.seed)
    real_np = signals.numpy()
    real_y = y_types.numpy()
    per_class_quality, accepted = {}, {}
    for cls, n_gen in quota.items():
        gen_sig, gen_sev = generate(vae, cls, max(n_gen, 8), vcfg, rng)
        gen_np = gen_sig.numpy()
        q = quality_report(gen_np, np.full(len(gen_np), cls), real_np, real_y)
        per_class_quality[cls] = q
        if q["genel"] >= vcfg.quality_threshold:
            accepted[cls] = (gen_sig, gen_sev, q["genel"])
            log(f"  {FAULT_CLASSES[cls]}: kalite {q['genel']:.2f} ✓ ({len(gen_np)} örnek)")
        else:
            log(f"  {FAULT_CLASSES[cls]}: kalite {q['genel']:.2f} ✗ reddedildi")

    data_card = {
        "uretim_kotasi": {FAULT_CLASSES[c]: n for c, n in quota.items()},
        "kalite_esigi": vcfg.quality_threshold,
        "sinif_kalite": {FAULT_CLASSES[c]: q for c, q in per_class_quality.items()},
        "kabul_edilen": {FAULT_CLASSES[c]: len(v[0]) for c, v in accepted.items()},
    }
    (OUT_DIR / "faultverse_data_card.json").write_text(
        json.dumps(data_card, indent=2, ensure_ascii=False), encoding="utf-8")

    # ---------------- 5. Enjeksiyon (A→B) ve artırımlı eğitim ----------------
    log("Sentetik sinyaller grafa enjekte ediliyor…")
    # Enjeksiyon IEEE 33 topolojisinde yapılır (one_hop/two_hop ve aday baralar
    # o grafa aittir); varyant fiderlerden taban örnek seçilirse edge_index
    # uyuşmaz. Bu yüzden taban havuzu yalnızca IEEE 33'ten süzülür.
    healthy_bases = [s for s in train_set
                     if int(s.y_type) == 0 and s.topology == "ieee33"]
    one_hop, two_hop = hop_neighbors(train_set[0].edge_index, grid33.n_nodes)
    bus_pos = {b: i for i, b in enumerate(grid33.net.bus.index)}
    candidates = [bus_pos[b] for b in grid33.candidate_fault_buses()]
    synth = []
    for cls, (sig, sev, qual) in accepted.items():
        for i in range(len(sig)):
            base = healthy_bases[int(rng.integers(len(healthy_bases)))]
            fb = int(rng.choice(candidates))
            synth.append(inject(base, sig[i], fb, cls, float(sev[i]), qual,
                                one_hop, two_hop))
    log(f"  {len(synth)} sentetik graf örneği hazır.")

    log("Ablasyon 4/4 — + sentetik artırım (gerçek + sentetik)…")
    model_full, ablation["+ Sentetik artırım"] = train_and_eval(
        train_set + synth, val_set, eval_sets, mcfg, tcfg)

    # ---------------- 6. TSTR ve H3 (az etiket) ----------------
    log("TSTR: yalnız-gerçek / yalnız-sentetik / gerçek+sentetik…")
    tstr = {
        "yalniz_gercek": ablation["+ Fizik kaybı"]["test"],
        "gercek_arti_sentetik": ablation["+ Sentetik artırım"]["test"],
    }
    synth_only_train = healthy_bases + synth
    _, r = train_and_eval(synth_only_train, val_set, {"test": test_set}, mcfg, tcfg)
    tstr["yalniz_sentetik"] = r["test"]

    # ---- H3: az etiket rejiminde sentetiğin katkısı ----
    # DÜZELTİLDİ: önceden "yarım etiket + sentetik", TAM etiketli sentetiksiz
    # modelle karşılaştırılıyordu. Bu iki etkiyi birbirine karıştırır — veri
    # yarıya indi VE sentetik sınıf dengesini bozdu. H3'ün iddiası "sentetik,
    # eksik etiketi telafi eder"; doğru referans YARIM ETİKET TEK BAŞINA'dır.
    log("H3: %50 gerçek etiket — referans / +sentetik / +dengeli sentetik…")
    rng_h3 = np.random.default_rng(7)
    half = []
    for cls in range(5):
        cls_samples = [s for s in train_set if int(s.y_type) == cls]
        rng_h3.shuffle(cls_samples)
        half += cls_samples[: max(len(cls_samples) // 2, 1)]

    _, r_half_only = train_and_eval(half, val_set, {"test": test_set}, mcfg, tcfg)
    _, r_half = train_and_eval(half + synth, val_set, {"test": test_set}, mcfg, tcfg)

    # Ölçüldü: FaultVerse yalnız arıza sınıfı (1-4) üretir, enjekte edilen
    # sentetiklerin TAMAMI arızalıdır — yani her sentetik örnek modele
    # "sağlıklı değil" kanıtı olarak gider. Çöken tek sınıf sağlıklı oluyor
    # (sınıf 0 F1: tam 0,904 → +sentetik 0,875 → yarım+sentetik 0,643).
    # Bu kol, sağlıklı örnekleri çoğaltarak sağlıklı/arızalı oranını korur ve
    # düşüşün ne kadarının sınıf dengesizliğinden geldiğini ayırır.
    healthy_pool = [s for s in half if int(s.y_type) == 0]
    n_faulty = len(half) - len(healthy_pool)
    n_dup = int(round(len(healthy_pool) * len(synth) / max(n_faulty, 1)))
    dup = [healthy_pool[int(rng_h3.integers(len(healthy_pool)))]
           for _ in range(n_dup)] if healthy_pool else []
    _, r_half_bal = train_and_eval(half + synth + dup, val_set,
                                   {"test": test_set}, mcfg, tcfg)
    h3_healthy_share = {
        "yarim": len(healthy_pool) / max(len(half), 1),
        "yarim_arti_sentetik": len(healthy_pool) / max(len(half) + len(synth), 1),
        "dengeli": (len(healthy_pool) + n_dup) /
                   max(len(half) + len(synth) + n_dup, 1),
        "cogaltilan_saglikli": n_dup,
        "sentetik_gercek_orani": len(synth) / max(len(half), 1),
    }
    log(f"  sağlıklı pay: yarım {h3_healthy_share['yarim']:.3f} → +sentetik "
        f"{h3_healthy_share['yarim_arti_sentetik']:.3f} → dengeli "
        f"{h3_healthy_share['dengeli']:.3f} ({n_dup} kopya)")

    # ---------------- 7. Belirsizlik + demo ----------------
    log("MC-dropout belirsizliği ve demo figürü (görülmemiş topoloji)…")
    unc = predict_with_uncertainty(model_full, unseen_set,
                                   n_samples=tcfg.mc_dropout_samples)
    demo_idx = next(i for i, s in enumerate(unseen_set) if int(s.y_type) > 0)
    s_demo = unseen_set[demo_idx]
    probs = unc["loc_probs"][demo_idx].numpy()
    pred_bus = int(probs.argmax())
    conf = float(probs.max())
    std = float(unc["loc_std"][demo_idx][pred_bus])
    pred_cls = int(unc["type_probs"][demo_idx].argmax())
    fig_demo_network(
        s_demo.edge_index, probs, int(s_demo.y_bus), pred_bus,
        f"Görülmemiş topolojide teşhis — tahmin: {FAULT_CLASSES[pred_cls]} "
        f"(güven {conf:.2f} ± {std:.2f})",
        fig_dir / "fig_demo_network.png")

    # ---------------- 8. Hipotez kontrolleri ve rapor ----------------
    f1_real = ablation["+ Fizik kaybı"]["test"]["per_class_f1"]
    f1_aug = ablation["+ Sentetik artırım"]["test"]["per_class_f1"]
    rare_gain = (f1_aug.get(4, 0) - f1_real.get(4, 0)) * 100
    h2_gain = (ablation["+ Fizik kaybı"]["unseen"]["loc_accuracy"] -
               ablation["+ Uzay-zamansal"]["unseen"]["loc_accuracy"]) * 100
    unseen_acc = ablation["+ Sentetik artırım"]["unseen"]["loc_accuracy"]
    # H3 ölçütü: sentetik, YARIM etiketle eğitilen modele ne katıyor?
    # (eski ölçüt tam etiketli modelle karşılaştırıyordu — bkz. yukarıdaki not)
    h3_delta = (r_half["test"]["type_f1_macro"] -
                r_half_only["test"]["type_f1_macro"]) * 100
    h3_delta_dengeli = (r_half_bal["test"]["type_f1_macro"] -
                        r_half_only["test"]["type_f1_macro"]) * 100
    h3_delta_eski = (r_half["test"]["type_f1_macro"] -
                     ablation["+ Fizik kaybı"]["test"]["type_f1_macro"]) * 100
    h4_drop = (ablation["+ Uzay-zamansal"]["test"]["constraint_violation"] -
               ablation["+ Sentetik artırım"]["test"]["constraint_violation"])

    report = {
        "ablasyon": ablation,
        "tstr": tstr,
        "h3_yarim_etiket": r_half,
        "h3_yarim_etiket_referans": r_half_only,
        "h3_yarim_etiket_dengeli": r_half_bal,
        "hipotezler": {
            "H1_nadir_sinif_f1_kazanci_puan": round(rare_gain, 1),
            "H1_hedef": ">= 5 puan",
            "H1_basarili": bool(rare_gain >= 5),
            "H2_fizik_inductive_kazanci_puan": round(h2_gain, 1),
            "H2_hedef": ">= 4 puan",
            "H2_basarili": bool(h2_gain >= 4),
            "KPI_gorulmemis_topoloji_dogruluk": round(unseen_acc, 3),
            "KPI_gorulmemis_topoloji_hop1": round(
                ablation["+ Sentetik artırım"]["unseen"]["loc_accuracy_hop1"], 3),
            "KPI_hedef": ">= 0.80",
            "KPI_basarili": bool(unseen_acc >= 0.80),
            "H3_yarim_etiket_f1_farki_puan": round(h3_delta, 1),
            "H3_hedef": ">= +1 puan (referans: yarım etiket TEK BAŞINA)",
            "H3_basarili": bool(h3_delta >= 1.0),
            # sağlıklı sınıfın payı korunduğunda sentetiğin katkısı
            "H3_dengeli_sentetik_puan": round(h3_delta_dengeli, 1),
            "H3_saglikli_pay": h3_healthy_share,
            # eski (hatalı) ölçüt — karşılaştırılabilirlik için saklanıyor:
            # yarım+sentetik'i TAM etiketli modelle kıyaslar, iki etkiyi karıştırır
            "H3_eski_olcut_tam_etikete_gore_puan": round(h3_delta_eski, 1),
            "H4_kisit_ihlali_dususu": round(h4_drop, 3),
            "H4_basarili": bool(h4_drop > 0),
            # H4 örneklemi: yalnız etiket düğümü fizik-denetlenebilir arızalılar
            "H4_orneklem_n": ablation["+ Sentetik artırım"]["test"]["constraint_violation_n"],
        },
        "faultverse_kalite": {FAULT_CLASSES[c]: q for c, q in per_class_quality.items()},
        # VAE'nin gerçekten gördüğü arıza penceresi sayısı (sınıf başına).
        # Site "mevcut örnek sayısı"nı buradan okur: --extra-rare ile nadir
        # sınıf takviye edildiğinde eski sabit (12) yanıltıcı oluyordu.
        "faultverse_gercek_pencere": {FAULT_CLASSES[c]: int(counts[c])
                                      for c in range(1, 5)},
        "kismi_gozlenebilirlik": {
            # verideki GERÇEK kapsama seviyeleri (config değil) — eski önbellek
            # sessizce tam kapsamaya düşerse rapor bunu gizleyemez
            "kapsama_seviyeleri": sorted(
                float(c) for c in
                ablation["+ Sentetik artırım"]["test"]["by_coverage"]),
            "test_by_coverage": ablation["+ Sentetik artırım"]["test"]["by_coverage"],
            "unseen_by_coverage": ablation["+ Sentetik artırım"]["unseen"]["by_coverage"],
        },
        "demo": {"topoloji": "cigre_mv", "gercek_dugum": int(s_demo.y_bus),
                 "tahmin_dugum": pred_bus, "guven": round(conf, 3),
                 "belirsizlik_std": round(std, 3)},
    }
    (OUT_DIR / "report.json").write_text(
        json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")

    # figürler
    fig_per_class_f1(f1_real, f1_aug, fig_dir / "fig_per_class_f1.png")
    fig_ablation(ablation, fig_dir / "fig_ablation.png")
    fig_inductive(ablation, fig_dir / "fig_inductive.png")
    fig_quality(per_class_quality, fig_dir / "fig_quality.png")
    fig_coverage(ablation["+ Sentetik artırım"]["test"]["by_coverage"],
                 ablation["+ Sentetik artırım"]["unseen"]["by_coverage"],
                 fig_dir / "fig_coverage.png")

    # modeller
    mdir = OUT_DIR / "models"
    mdir.mkdir(exist_ok=True)
    torch.save(model_full.state_dict(), mdir / "topofault_full.pt")
    torch.save(vae.state_dict(), mdir / "faultverse_vae.pt")

    log("=" * 60)
    log("ÖZET")
    for name, res in ablation.items():
        log(f"  {name:22s} test F1 {res['test']['type_f1_macro']:.3f} | "
            f"konum {res['test']['loc_accuracy']:.3f} "
            f"(hop1 {res['test']['loc_accuracy_hop1']:.3f}) | "
            f"unseen konum {res['unseen']['loc_accuracy']:.3f} "
            f"(hop1 {res['unseen']['loc_accuracy_hop1']:.3f}) | "
            f"hop {res['unseen']['mean_hop_error']:.2f}")
    for k, v in report["hipotezler"].items():
        log(f"  {k}: {v}")
    log(f"Rapor: {OUT_DIR / 'report.json'}")


if __name__ == "__main__":
    main()
