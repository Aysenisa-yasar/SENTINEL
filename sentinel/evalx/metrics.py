"""Değerlendirme metrikleri: tespit F1, tür F1, konum doğruluğu, hop hatası,
fizik kısıt ihlali (H4) ve sınıf-bazlı F1 (kapalı döngü girdisi)."""
import networkx as nx
import numpy as np
import torch
from sklearn.metrics import f1_score

from ..topofault.physics import constraint_violation_rate


def build_nx(edge_index: torch.Tensor) -> nx.Graph:
    g = nx.Graph()
    g.add_edges_from(edge_index.t().tolist())
    return g


def evaluate(preds: dict, samples) -> dict:
    y_type = torch.cat([s.y_type for s in samples]).numpy()
    y_bus = torch.cat([s.y_bus for s in samples]).numpy()
    p_type = preds["type_probs"].argmax(dim=1).numpy()
    p_bus = preds["loc_probs"].argmax(dim=1).numpy()

    det_true, det_pred = (y_type > 0).astype(int), (p_type > 0).astype(int)
    faulty = y_type > 0

    per_class = {}
    for c in range(5):
        if (y_type == c).any():
            per_class[c] = float(f1_score(y_type == c, p_type == c, zero_division=0))

    g = build_nx(samples[0].edge_index)
    hops = []
    for pb, tb in zip(p_bus[faulty], y_bus[faulty]):
        try:
            hops.append(nx.shortest_path_length(g, int(pb), int(tb)))
        except nx.NetworkXNoPath:
            hops.append(g.number_of_nodes())
    hops = np.array(hops)

    # kısmi gözlenebilirlik: sensör kapsama seviyesine göre katmanlı başarı
    coverage = np.array([float(getattr(s, "provenance", {}).get("coverage", 1.0))
                         for s in samples])
    cov_faulty = coverage[faulty]
    by_coverage = {}
    for c in sorted(set(coverage.tolist())):
        m = coverage == c
        mf = cov_faulty == c
        entry = {
            "n": int(m.sum()),
            "type_f1_macro": float(f1_score(y_type[m], p_type[m],
                                            average="macro", zero_division=0)),
        }
        if mf.any():
            entry["loc_accuracy"] = float(
                (p_bus[faulty][mf] == y_bus[faulty][mf]).mean())
            entry["loc_accuracy_hop1"] = float(np.mean(hops[mf] <= 1))
        by_coverage[f"{c:.2f}"] = entry

    residual = torch.stack([s.residual for s in samples])
    cv_rate, cv_n = constraint_violation_rate(
        preds["loc_probs"], residual, torch.tensor(y_type),
        edge_index=samples[0].phys_edge_index,   # yalnız elektriksel kenarlar
        res_valid=torch.stack([s.res_valid for s in samples]),
        y_bus=torch.tensor(y_bus))
    return {
        "detection_f1": float(f1_score(det_true, det_pred, zero_division=0)),
        "type_f1_macro": float(f1_score(y_type, p_type, average="macro", zero_division=0)),
        "per_class_f1": per_class,
        "loc_accuracy": float((p_bus[faulty] == y_bus[faulty]).mean()) if faulty.any() else 0.0,
        "loc_accuracy_hop1": float(np.mean(hops <= 1)) if len(hops) else 0.0,
        "mean_hop_error": float(np.mean(hops)) if len(hops) else 0.0,
        "by_coverage": by_coverage,
        "constraint_violation": cv_rate,
        "constraint_violation_n": cv_n,   # H4 örneklemi (destekli arızalılar)
        "n_samples": int(len(samples)),
    }
