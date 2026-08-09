"""Durum raporunun teşhis yükünü önceden üretir (buluta deploy için).

Neden: api_server raporu zaten SABİT bir senaryodan üretiyordu — onay
işleyicisi make_report'a index=2'yi sabit geçiyor ve model deterministik
(led_bridge.diagnose, sabit mc_seed ile fork_rng kullanır). Yani her onayda
birebir aynı teşhis yeniden hesaplanıyordu.

Bu hesabı bir kez yapıp JSON'a dökünce servis torch, torch_geometric,
pandapower ve 22 MB'lık senaryo önbelleğine ihtiyaç duymadan çalışır —
yalnız Python stdlib yeter. Ücretsiz bulut katmanlarında derleme ve bellek
sorunu ortadan kalkar, soğuk başlangıç dakikalardan saniyeye iner.

Rapor içeriği değişmez: biçimlendirmeyi (ve talep edenin adını) servis yine
build_status_report ile üretir; yalnız teşhis hazır gelir.

Çıktı: deploy/report_payload.json  (birkaç KB, depoya commit'lenir)

Kullanım:
    python scripts/export_report_payload.py
    python scripts/export_report_payload.py --index 2
"""
import argparse
import json
import sys
from pathlib import Path

import torch

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from sentinel.config import DATA_DIR, OUT_DIR, ModelConfig
from sentinel.data.dataset import build_dataset
from sentinel.demo_protocol import display_node_label
from sentinel.sim.networks import load_grid
from sentinel.sim.scenarios import silence_solver_noise
from sentinel.topofault.model import TopoFault

from led_bridge import diagnose

TOPOLOGIES = ("ieee33", "cigre_mv")
OUT_PATH = ROOT / "deploy" / "report_payload.json"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--index", type=int, default=2,
                    help="senaryo indeksi — api_server'ın onay akışında "
                         "kullandığı sabit değerle aynı olmalı (2)")
    ap.add_argument("--out", default=str(OUT_PATH))
    args = ap.parse_args()

    silence_solver_noise()
    model_path = OUT_DIR / "models" / "topofault_full.pt"
    if not model_path.exists():
        raise SystemExit(f"Model yok: {model_path} — önce run_pipeline.py")
    cache = DATA_DIR / "processed.pt"
    if not cache.exists():
        raise SystemExit(f"Senaryo önbelleği yok: {cache}")

    model = TopoFault(ModelConfig())
    model.load_state_dict(torch.load(model_path, weights_only=True))
    model.eval()
    scen = torch.load(cache, weights_only=False)["scen"]

    payload = {}
    for topo in TOPOLOGIES:
        grid = load_grid(topo)
        split = "unseen" if topo == "cigre_mv" else "test"
        pool = [s for s in scen[split] if s.y_type > 0] or scen[split]
        sc = pool[args.index % len(pool)]
        samples, _ = build_dataset([sc], grid)
        diag = diagnose(model, samples[0], grid, topo)
        payload[topo] = {
            "diag": diag,
            "node_labels": [display_node_label(grid, i)
                            for i in range(len(grid.net.bus))],
        }
        print(f"{topo}: düğüm {diag['fault_node']} "
              f"({diag['fault_type_tr']}, güven {diag['confidence']:.3f}, "
              f"gerçek {diag['true_node']})")

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(payload, ensure_ascii=False, indent=1),
                   encoding="utf-8")
    print(f"\nYazıldı: {out} ({out.stat().st_size / 1024:.1f} KB)")
    print("Bu dosya depoya commit'lenir; servis onu okuyunca torch'suz çalışır.")


if __name__ == "__main__":
    main()
