"""SENTINEL LED köprüsü — laptop tarafı.

Bir arıza senaryosunu TopoFault ile teşhis eder ve sonucu Raspberry Pi
üzerindeki LED sunucusuna (hardware/led_server.py) JSON olarak gönderir.
Çıkarım burada koşar; Pi yalnızca LED sürer.

Kullanım:
    python scripts/led_bridge.py --dry-run             # ağa çıkmadan dene
    python scripts/led_bridge.py --host 192.168.1.42   # Pi'ye gönder
    python scripts/led_bridge.py --topology cigre_mv   # görülmemiş topoloji
    python scripts/led_bridge.py --simulate            # taze senaryo üret
    python scripts/led_bridge.py --loop 5              # 5 senaryoyu sırayla oynat

Mesaj sözleşmesi (POST /fault):
    {"schema": 1, "topology": "ieee33", "n_nodes": 33,
     "fault_node": 13,          # 0-tabanlı YEREL düğüm indeksi (LED eşlemesi bunu kullanır)
     "bus": 14,                 # pandapower bara numarası (insan okuması için)
     "fault_type": "short_circuit", "fault_type_tr": "Kısa devre",
     "confidence": 0.927, "uncertainty": 0.031, "severity": 1.84,
     "node_probs": [...], "sensor_mask": [...], "true_node": 13}
"""
import argparse
import json
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

import numpy as np
import torch

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from sentinel import FAULT_CLASSES
from sentinel.config import DATA_DIR, OUT_DIR, ModelConfig, SimConfig, TrainConfig
from sentinel.data.dataset import build_dataset
from sentinel.sim.networks import load_grid
from sentinel.sim.scenarios import simulate_scenario
from sentinel.topofault.model import TopoFault
from sentinel.topofault.train import predict_with_uncertainty

CLASS_TR = ["Sağlıklı", "Kısa devre", "Hat kopması", "Aşırı yük", "Faz dengesizliği"]
SPLIT_OF = {"ieee33": "test", "cigre_mv": "unseen"}


def say(msg: str):
    """Windows cp1254 konsolu bazı karakterleri kodlayamaz — güvenli yazdırma."""
    try:
        print(msg, flush=True)
    except UnicodeEncodeError:
        enc = sys.stdout.encoding or "ascii"
        print(msg.encode(enc, "replace").decode(enc), flush=True)


def load_model() -> TopoFault:
    path = OUT_DIR / "models" / "topofault_full.pt"
    if not path.exists():
        raise SystemExit(f"Model bulunamadı: {path}\n"
                         "Önce 'python scripts/run_pipeline.py' ile eğitin.")
    model = TopoFault(ModelConfig())
    try:
        model.load_state_dict(torch.load(path, weights_only=True))
    except RuntimeError as e:
        raise SystemExit(
            "topofault_full.pt bu mimariyle uyumsuz (girdi kanal sayısı değişmiş "
            "olabilir). 'python scripts/run_pipeline.py' ile yeniden üretin.\n"
            f"{e}")
    model.eval()
    return model


def load_cache() -> dict:
    cache = DATA_DIR / "processed.pt"
    if not cache.exists():
        raise SystemExit(f"Senaryo önbelleği yok: {cache}\n"
                         "Önce 'python scripts/run_pipeline.py' çalıştırın.")
    blob = torch.load(cache, weights_only=False)
    if blob.get("schema", 1) < 2:
        raise SystemExit("data/processed.pt eski şemadan (sensör maskesi yok). "
                         "'python scripts/run_pipeline.py' ile yenileyin.")
    return blob["scen"]


def pick_scenarios(scen: dict, grid, topology: str, count: int, simulate: bool, seed: int):
    """Değerlendirme bölmesinden arızalı senaryo seçer (ya da tazesini üretir)."""
    # normalizasyon istatistiği daima eğitim topolojisinin sağlıklı davranışından
    _, stats33 = build_dataset(scen["train"], load_grid("ieee33"))
    stats = stats33 if topology == "ieee33" else None

    if simulate:
        rng = np.random.default_rng(seed)
        cfg = SimConfig()
        out = []
        while len(out) < count:
            sc = simulate_scenario(grid, int(rng.integers(1, 5)), cfg, rng)
            if sc is not None:
                out.append(sc)
        raw = out
    else:
        pool = [s for s in scen[SPLIT_OF[topology]] if s.y_type > 0]
        rng = np.random.default_rng(seed)
        idx = rng.choice(len(pool), size=min(count, len(pool)), replace=False)
        raw = [pool[int(i)] for i in idx]

    samples, _ = build_dataset(raw, grid, stats)
    return raw, samples


def diagnose(model: TopoFault, sample, grid, topology: str) -> dict:
    """Tek senaryoyu teşhis edip Pi'ye gidecek mesajı kurar."""
    unc = predict_with_uncertainty(model, [sample], n_samples=TrainConfig().mc_dropout_samples)
    probs = unc["loc_probs"][0].numpy()
    node = int(probs.argmax())
    cls = int(unc["type_probs"][0].argmax())
    bus = int(list(grid.net.bus.index)[node])
    return {
        "schema": 1,
        "topology": topology,
        "n_nodes": int(len(probs)),
        "fault_node": node,
        "bus": bus,
        "fault_type": FAULT_CLASSES[cls],
        "fault_type_tr": CLASS_TR[cls],
        "confidence": round(float(probs.max()), 4),
        "uncertainty": round(float(unc["loc_std"][0][node]), 4),
        "severity": round(float(sample.severity), 3),
        "node_probs": [round(float(p), 5) for p in probs],
        "sensor_mask": [int(v) for v in sample.sensor_mask],
        "true_node": int(sample.y_bus),
    }


def post(host: str, path: str, payload: dict, timeout: float = 4.0) -> dict | None:
    url = f"http://{host}{path}"
    req = urllib.request.Request(
        url, data=json.dumps(payload, ensure_ascii=False).encode(),
        headers={"Content-Type": "application/json"}, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.loads(r.read() or b"{}")
    except urllib.error.URLError as e:
        print(f"  ! Pi'ye ulaşılamadı ({url}): {e.reason}")
        return None


def main():
    ap = argparse.ArgumentParser(description="SENTINEL → Raspberry Pi LED köprüsü")
    ap.add_argument("--host", default="raspberrypi.local:8080",
                    help="Pi adresi (ör. 192.168.1.42:8080)")
    ap.add_argument("--topology", default="ieee33", choices=["ieee33", "cigre_mv"])
    ap.add_argument("--loop", type=int, default=1, help="oynatılacak senaryo sayısı")
    ap.add_argument("--simulate", action="store_true", help="önbellek yerine taze üret")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--delay", type=float, default=6.0, help="senaryolar arası bekleme (sn)")
    ap.add_argument("--dry-run", action="store_true", help="ağa çıkma, yalnız yazdır")
    args = ap.parse_args()

    say("Şebeke ve model yükleniyor...")
    grid = load_grid(args.topology)
    model = load_model()
    scen = load_cache()
    raw, samples = pick_scenarios(scen, grid, args.topology, args.loop,
                                  args.simulate, args.seed)

    if not args.dry_run:
        try:
            with urllib.request.urlopen(f"http://{args.host}/health", timeout=3) as r:
                info = json.loads(r.read())
            say(f"Pi bağlı: {info['leds']} LED, sürücü {info['driver']}")
        except urllib.error.URLError as e:
            say(f"UYARI: Pi'ye ulaşılamıyor ({e.reason}) - yine de denenecek.")

    for i, sample in enumerate(samples, 1):
        say(f"\n[{i}/{len(samples)}] senaryo teşhis ediliyor...")
        if not args.dry_run:
            # tarama da topolojiyle sınırlı koşsun (şerit daha uzun olabilir)
            post(args.host, "/scan", {
                "topology": args.topology,
                "n_nodes": int(grid.n_nodes),
                "sensor_mask": [int(v) for v in sample.sensor_mask],
            })
        payload = diagnose(model, sample, grid, args.topology)
        hit = "ISABET" if payload["fault_node"] == payload["true_node"] else "ISKA"
        say(f"  tahmin: düğüm {payload['fault_node']} (bara {payload['bus']}) | "
            f"{payload['fault_type_tr']} | güven {payload['confidence']:.3f} "
            f"+/- {payload['uncertainty']:.3f}")
        say(f"  gerçek: düğüm {payload['true_node']} -> {hit} | "
            f"sensör kapsaması %{100 * np.mean(payload['sensor_mask']):.0f}")
        if args.dry_run:
            say("  (dry-run: gönderilmedi)")
        else:
            if post(args.host, "/fault", payload):
                say("  -> Pi'ye gönderildi, LED yakıldı")
        if i < len(samples):
            time.sleep(args.delay)


if __name__ == "__main__":
    main()
