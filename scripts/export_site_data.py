"""Tanıtım sitesi için gerçek simülasyon + sonuç verisini dışa aktarır.

Çıktı: site/site_data.js (ve varsa ../SENTINEL-site/site_data.js) —
`window.SENTINEL_DATA` altında:
  - topolojiler (gerçek koordinat + kenar listesi)
  - topoloji başına 4 gerçek arıza senaryosu (vm/residüel zaman serileri)
  - eğitilmiş TopoFault modelinin bu senaryolardaki gerçek tahminleri
  - report.json'daki tüm metrik ve hipotez sonuçları
"""
import json
import sys
from pathlib import Path

import networkx as nx
import numpy as np
import torch

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from sentinel import FAULT_CLASSES
from sentinel.config import DATA_DIR, OUT_DIR, ROOT, ModelConfig
from sentinel.data.dataset import build_dataset
from sentinel.sim.networks import load_grid
from sentinel.topofault.model import TopoFault
from sentinel.topofault.train import predict

CLASS_TR = ["Sağlıklı", "Kısa devre", "Hat kopması", "Aşırı yük", "Faz dengesizliği"]


def layout(edge_index: np.ndarray, n: int) -> list:
    g = nx.Graph()
    g.add_nodes_from(range(n))
    g.add_edges_from(edge_index.T.tolist())
    pos = nx.kamada_kawai_layout(g)
    xs = np.array([pos[i] for i in range(n)])
    xs = (xs - xs.min(0)) / (xs.max(0) - xs.min(0) + 1e-9)
    return [[round(float(x), 4), round(float(1 - y), 4)] for x, y in xs]


def unique_edges(edge_index: np.ndarray) -> list:
    seen, out = set(), []
    for s, d in edge_index.T.tolist():
        k = (min(s, d), max(s, d))
        if k not in seen:
            seen.add(k)
            out.append(list(k))
    return out


def main():
    report = json.loads((OUT_DIR / "report.json").read_text(encoding="utf-8"))
    card = json.loads((OUT_DIR / "faultverse_data_card.json").read_text(encoding="utf-8"))
    blob = torch.load(DATA_DIR / "processed.pt", weights_only=False)
    scen = blob["scen"]
    # şema koruması: maskesiz (özellik öncesi) önbellek + 7 kanallı model
    # karışımı sessizce tam-kapsama "gerçek tahmin" üretirdi — reddet
    if blob.get("schema", 1) < 3 or any(
            getattr(s, "sensor_mask", None) is None
            for split in scen.values() for s in split):
        raise SystemExit(
            "data/processed.pt eski veri sözleşmesinden (üç fazlı 6 kanal "
            "bekleniyor). Önce 'python scripts/run_pipeline.py' ile veri+modeli "
            "birlikte yeniden üretin.")

    grids = {"ieee33": load_grid("ieee33"), "cigre_mv": load_grid("cigre_mv")}
    model = TopoFault(ModelConfig())
    try:
        model.load_state_dict(torch.load(OUT_DIR / "models" / "topofault_full.pt",
                                         weights_only=True))
    except RuntimeError as e:
        raise SystemExit(
            "topofault_full.pt bu mimariyle uyumsuz (muhtemelen sensör maskesi "
            "özelliğinden önce eğitilmiş; girdi kanal sayısı değişti). Önce "
            f"'python scripts/run_pipeline.py' ile modeli yeniden üretin.\n{e}")
    model.eval()

    train_set, stats33 = build_dataset(scen["train"], grids["ieee33"])
    test_set, _ = build_dataset(scen["test"], grids["ieee33"], stats33)
    unseen_set, _ = build_dataset(scen["unseen"], grids["cigre_mv"])
    pools = {"ieee33": (scen["test"], test_set), "cigre_mv": (scen["unseen"], unseen_set)}

    topos = {}
    for name, g in grids.items():
        topos[name] = {
            "label": "IEEE 33-bus · eğitim topolojisi" if name == "ieee33"
                     else "CIGRE MV · görülmemiş topoloji",
            "n": g.n_nodes,
            "coords": layout(g.edge_index, g.n_nodes),
            "edges": unique_edges(g.edge_index),
        }

    scenarios = {}
    for name, (raw, samples) in pools.items():
        preds = predict(model, samples, batch_size=8)
        nxg = nx.Graph()
        nxg.add_edges_from(topos[name]["edges"])
        chosen = []
        for cls in (1, 2, 3, 4):
            idxs = [i for i, s in enumerate(raw) if s.y_type == cls]
            correct = [i for i in idxs
                       if int(preds["loc_probs"][i].argmax()) == raw[i].y_bus]
            mid = [i for i in correct if 0.8 <= raw[i].severity <= 2.0]
            pick = (mid or correct or idxs)[0]
            chosen.append(pick)
        out = []
        for i in chosen:
            s = raw[i]
            lp = preds["loc_probs"][i]
            pb = int(lp.argmax())
            hop = (nx.shortest_path_length(nxg, pb, int(s.y_bus))
                   if nx.has_path(nxg, pb, int(s.y_bus)) else -1)
            out.append({
                "class": int(s.y_type),
                "label": CLASS_TR[s.y_type],
                "severity": round(float(s.severity), 2),
                "trueBus": int(s.y_bus),
                "vm": np.round(s.X[:, :, 0], 4).tolist(),        # |V1| pozitif bileşen
                "v2": np.round(s.X[:, :, 4], 3).tolist(),        # negatif bileşen %
                "v0": np.round(s.X[:, :, 5], 3).tolist(),        # sıfır bileşen %
                "res": np.round(samples[i].residual.numpy(), 3).tolist(),
                "mask": [int(v) for v in s.sensor_mask],
                "resValid": [int(v) for v in samples[i].res_valid],
                "coverage": float(s.provenance.get("coverage", 1.0)),
                "locProbs": np.round(lp.numpy(), 4).tolist(),
                "predBus": pb,
                "conf": round(float(lp.max()), 3),
                "typePred": int(preds["type_probs"][i].argmax()),
                "typeConf": round(float(preds["type_probs"][i].max()), 3),
                "hopError": hop,
            })
        scenarios[name] = out

    # üretim tarihi rapordan türetilir; elle yazılırsa veri tazelendiğinde
    # sessizce yanlış kalır
    from datetime import datetime
    data = {
        "generated": datetime.fromtimestamp(
            (OUT_DIR / "report.json").stat().st_mtime).strftime("%Y-%m-%d"),
        "classes": CLASS_TR,
        "topologies": topos,
        "scenarios": scenarios,
        "report": report,
        "dataCard": card,
        "counts": {k: len(v) for k, v in scen.items()},
    }
    js = "window.SENTINEL_DATA = " + json.dumps(
        data, ensure_ascii=False, separators=(",", ":")) + ";\n"

    site_dir = ROOT / "site"
    site_dir.mkdir(exist_ok=True)
    (site_dir / "site_data.js").write_text(js, encoding="utf-8")
    ext = ROOT.parent / "SENTINEL-site"
    if ext.exists():
        (ext / "site_data.js").write_text(js, encoding="utf-8")
    print(f"site_data.js yazildi ({len(js) / 1024:.0f} KB): {site_dir} ve {ext}")


if __name__ == "__main__":
    main()
