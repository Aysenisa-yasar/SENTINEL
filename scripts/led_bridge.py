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
    python scripts/led_bridge.py --dry-run --matlab-feed matlab/live_feed.jsonl

``--matlab-feed`` verildiğinde aynı kör tahmin canonical JSONL akışına da
yazılır. Gerçek düğüm tahmin mesajında bulunmaz; ayrı ``reveal`` olayıyla açılır.

Mesaj sözleşmesi (POST /fault):
    {"schema": 1, "topology": "ieee33", "n_nodes": 33,
     "fault_node": 13,          # 0-tabanlı YEREL düğüm indeksi (LED eşlemesi bunu kullanır)
     "bus": 13, "bus_label": "14",  # ham pandapower anahtarı + insan etiketi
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
import uuid
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import torch

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from sentinel import FAULT_CLASSES
from sentinel.config import DATA_DIR, OUT_DIR, ROOT, ModelConfig, SimConfig, TrainConfig
from sentinel.data.dataset import build_dataset
from sentinel.demo_protocol import (append_jsonl, clear_event, display_node_label,
                                    prediction_event, reset_jsonl, reveal_event,
                                    scan_event, wait_event,
                                    write_topology_catalog)
from sentinel.sim.networks import load_grid
from sentinel.sim.scenarios import simulate_scenario
from sentinel.topofault.model import TopoFault
from sentinel.topofault.train import predict_with_uncertainty

CLASS_TR = ["Sağlıklı", "Kısa devre", "Hat kopması", "Aşırı yük", "Faz dengesizliği"]
SPLIT_OF = {"ieee33": "test", "cigre_mv": "unseen"}
TOPOLOGY_LABELS = {
    "ieee33": "IEEE 33-bus · eğitim topolojisi",
    "cigre_mv": "CIGRE MV · görülmemiş topoloji",
}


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


def diagnose(model: TopoFault, sample, grid, topology: str,
             mc_seed: int = 0) -> dict:
    """Tek senaryoyu teşhis edip Pi'ye gidecek mesajı kurar."""
    # MC-dropout is stochastic by design, but a stage/demo run must be
    # reproducible. fork_rng restores the caller's RNG state afterwards.
    with torch.random.fork_rng():
        torch.manual_seed(mc_seed)
        unc = predict_with_uncertainty(
            model, [sample], n_samples=TrainConfig().mc_dropout_samples
        )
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
        "bus_label": display_node_label(grid, node),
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


def stamp_event(event: dict, scenario_id: str, sequence: int) -> dict:
    """Attach ordering metadata without changing the protocol payload."""
    event = dict(event)
    event.update({
        "scenario_id": scenario_id,
        "seq": int(sequence),
        "emitted_at": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
    })
    return event


def main():
    ap = argparse.ArgumentParser(
        description="SENTINEL - Raspberry Pi ve MATLAB demo köprüsü"
    )
    ap.add_argument("--host", default="raspberrypi.local:8080",
                    help="Pi adresi (ör. 192.168.1.42:8080)")
    ap.add_argument("--topology", default="ieee33", choices=["ieee33", "cigre_mv"])
    ap.add_argument("--loop", type=int, default=1, help="oynatılacak senaryo sayısı")
    ap.add_argument("--simulate", action="store_true", help="önbellek yerine taze üret")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--delay", type=float, default=6.0, help="senaryolar arası bekleme (sn)")
    ap.add_argument("--dry-run", action="store_true", help="ağa çıkma, yalnız yazdır")
    ap.add_argument("--matlab-feed", type=Path,
                    help="canonical olayların yazılacağı JSONL dosyası")
    ap.add_argument("--matlab-catalog", type=Path,
                    default=ROOT / "matlab" / "topologies.json",
                    help="MATLAB topoloji kataloğu")
    ap.add_argument("--reset-matlab-feed", action="store_true",
                    help="ilk olaydan önce mevcut JSONL akışını temizle")
    ap.add_argument("--scan-duration", type=float, default=1.2,
                    help="MATLAB tarama animasyonu süresi (sn)")
    ap.add_argument("--reveal-delay", type=float, default=2.0,
                    help="tahminden sonra gerçek düğümü gösterme gecikmesi; <0 kapatır")
    ap.add_argument("--reveal-duration", type=float, default=2.5,
                    help="gerçek düğümün ekranda kalma süresi; <0 açık bırakır")
    args = ap.parse_args()

    if args.matlab_feed and args.reset_matlab_feed:
        reset_jsonl(args.matlab_feed)
        say(f"MATLAB akışı temizlendi: {args.matlab_feed}")

    say("Şebeke ve model yükleniyor...")
    grid = load_grid(args.topology)
    if args.matlab_feed:
        # Catalogue is generated from the same Python grids used by inference.
        catalogue_grids = [grid]
        for topology_name in SPLIT_OF:
            if topology_name != args.topology:
                catalogue_grids.append(load_grid(topology_name))
        write_topology_catalog(args.matlab_catalog, catalogue_grids, TOPOLOGY_LABELS)
        say(f"MATLAB topoloji kataloğu: {args.matlab_catalog}")
    model = load_model()
    scen = load_cache()
    raw, samples = pick_scenarios(scen, grid, args.topology, args.loop,
                                  args.simulate, args.seed)

    pi_can_reveal = False
    if not args.dry_run:
        try:
            with urllib.request.urlopen(f"http://{args.host}/health", timeout=3) as r:
                info = json.loads(r.read())
            say(f"Pi bağlı: {info['leds']} LED, sürücü {info['driver']}")
            pi_can_reveal = "reveal" in info.get("events", [])
        except urllib.error.URLError as e:
            say(f"UYARI: Pi'ye ulaşılamıyor ({e.reason}) - yine de denenecek.")

    for i, sample in enumerate(samples, 1):
        scenario_id = f"{args.topology}-{uuid.uuid4().hex[:10]}"
        say(f"\n[{i}/{len(samples)}] senaryo teşhis ediliyor...")
        scan_payload = stamp_event(scan_event(
            args.topology,
            int(grid.n_nodes),
            [int(v) for v in sample.sensor_mask],
            duration=args.scan_duration,
        ), scenario_id, 1)
        if args.matlab_feed:
            append_jsonl(args.matlab_feed, scan_payload)
        if not args.dry_run:
            # tarama da topolojiyle sınırlı koşsun (şerit daha uzun olabilir)
            post(args.host, "/scan", scan_payload)
        payload = diagnose(model, sample, grid, args.topology,
                           mc_seed=args.seed + i - 1)
        blind_prediction = stamp_event(prediction_event(payload), scenario_id, 2)
        hit = "ISABET" if payload["fault_node"] == payload["true_node"] else "ISKA"
        say(f"  tahmin: düğüm {payload['fault_node']} (bara {payload['bus']}) | "
            f"{payload['fault_type_tr']} | güven {payload['confidence']:.3f} "
            f"+/- {payload['uncertainty']:.3f}")
        say(f"  gerçek: düğüm {payload['true_node']} -> {hit} | "
            f"sensör kapsaması %{100 * np.mean(payload['sensor_mask']):.0f}")
        if args.dry_run:
            say("  (dry-run: Pi'ye gönderilmedi)")
        else:
            if post(args.host, "/fault", blind_prediction):
                say("  -> Pi'ye gönderildi, LED yakıldı")

        if args.matlab_feed:
            append_jsonl(args.matlab_feed, blind_prediction)
            say(f"  -> MATLAB akışına yazıldı: {args.matlab_feed}")

        if args.reveal_delay >= 0 and (args.matlab_feed or pi_can_reveal):
            if args.matlab_feed and args.reveal_delay:
                append_jsonl(args.matlab_feed, stamp_event(
                    wait_event(args.reveal_delay), scenario_id, 3))
            if args.reveal_delay:
                time.sleep(args.reveal_delay)
            truth = stamp_event(reveal_event(payload), scenario_id, 4)
            if args.matlab_feed:
                append_jsonl(args.matlab_feed, truth)
            if not args.dry_run and pi_can_reveal:
                post(args.host, "/reveal", truth)
            say(f"  -> gerçek düğüm açıldı: {payload['true_node']} ({hit})")
            if args.reveal_duration >= 0:
                if args.matlab_feed and args.reveal_duration:
                    append_jsonl(args.matlab_feed, stamp_event(
                        wait_event(args.reveal_duration), scenario_id, 5))
                if args.reveal_duration:
                    time.sleep(args.reveal_duration)
                clear = stamp_event(clear_event(
                    args.topology, int(grid.n_nodes), payload["sensor_mask"]
                ), scenario_id, 6)
                if args.matlab_feed:
                    append_jsonl(args.matlab_feed, clear)
                if not args.dry_run:
                    post(args.host, "/clear", clear)
        if i < len(samples):
            time.sleep(args.delay)


if __name__ == "__main__":
    main()
