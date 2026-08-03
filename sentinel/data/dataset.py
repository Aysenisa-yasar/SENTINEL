"""Veri sözleşmesi ve graf veri seti (rapor §5.3).

Veri sözleşmesi — iki modül bu formatta buluşur:
    Düğüm öznitelikleri : [N, T, 6] zaman serisi — z-skorlu
                          (|V1|, ∠V1, P, Q, V2/V1 %, V0/V1 %)
    Kenar öznitelikleri : [E, 4] (r_ohm, x_ohm, uzunluk, trafo_mu)
    Etiketler           : y_type (arıza türü), y_bus (yer), severity (şiddet)
    Köken (provenance)  : gerçek/sentetik bayrağı, üretim parametresi, kalite skoru

Normalizasyon: her şebekenin kendi SAĞLIKLI davranış istatistikleriyle yapılır
(işletmeci kendi şebekesinin normalini bilir) — böylece model görülmemiş
topolojiye taşınırken ölçek farkı sorun olmaz (inductive genelleme).
"""
from dataclasses import dataclass, field

import numpy as np
import torch
from torch_geometric.data import Data

from ..sim.networks import Grid
from ..sim.scenarios import Scenario


@dataclass
class NetworkStats:
    """Şebeke başına sağlıklı-durum kanal istatistikleri [N, C]."""
    mean: np.ndarray
    std: np.ndarray
    res_mean: np.ndarray   # [N] — DÜĞÜM BAŞINA sağlıklı residüel seviyesi
    res_std: np.ndarray    # [N]


def healthy_stats(scenarios: list[Scenario]) -> NetworkStats:
    healthy = [s for s in scenarios if s.y_type == 0]
    if not healthy:  # sağlıklı örnek yoksa arıza öncesi pencereleri kullan
        healthy = scenarios
    Xs = np.stack([s.X for s in healthy])          # [S, N, T, C]
    Rs = np.stack([s.residual for s in healthy])   # [S, N, T]
    mean = Xs.mean(axis=(0, 2))                    # [N, C]
    std = Xs.std(axis=(0, 2)) + 1e-6
    # residüel normalizasyonu DÜĞÜM BAŞINA: sistematik yerel taban (ör. trafo
    # komşuluğunda yaklaşım artığı) sıfırlanır; ölçüm kanallarıyla aynı ilke —
    # işletmeci her düğümün sağlıklı seviyesini bilir. Ortak std kullanılır ki
    # tepe büyüklükleri düğümler arasında karşılaştırılabilir kalsın.
    res_mean = Rs.mean(axis=(0, 2))                # [N]
    res_std = np.full_like(res_mean, float(Rs.std()) + 1e-9)
    return NetworkStats(mean=mean, std=std, res_mean=res_mean, res_std=res_std)


def to_graph_sample(sc: Scenario, grid: Grid, stats: NetworkStats) -> Data:
    """Bir senaryoyu PyG Data örneğine dönüştürür (veri sözleşmesi).

    Kısmi gözlenebilirlik burada uygulanır: maskeli düğümün ölçümü sağlıklı
    ortalamayla doldurulur (z-uzayında 0) ve maske ayrı kanal olarak modele
    verilir. Residüel yalnızca ölçümlerden hesaplanabildiği düğümlerde bırakılır
    (grid.residual_validity) — maskelenmiş bilgiden sızıntı olmaz.
    """
    mask = getattr(sc, "sensor_mask", None)
    if mask is None:
        mask = np.ones(sc.X.shape[0], dtype=np.float32)
    res_valid = grid.residual_validity(mask)

    Xz = np.clip((sc.X - stats.mean[:, None, :]) / stats.std[:, None, :], -8, 8)
    Xz[mask < 0.5] = 0.0
    Rz = np.clip((sc.residual - stats.res_mean[:, None]) / stats.res_std[:, None], -8, 8)
    Rz = Rz * res_valid[:, None]
    ea = grid.edge_attr / (grid.edge_attr.std(axis=0) + 1e-6)  # şebeke içi ölçekleme
    d = Data(
        x=torch.tensor(Xz, dtype=torch.float32),               # [N, T, C]
        edge_index=torch.tensor(grid.edge_index),
        edge_attr=torch.tensor(ea, dtype=torch.float32),
        residual=torch.tensor(Rz, dtype=torch.float32),        # [N, T]
        sensor_mask=torch.tensor(mask, dtype=torch.float32),   # [N]
        res_valid=torch.tensor(res_valid, dtype=torch.float32),# [N]
        y_type=torch.tensor([sc.y_type], dtype=torch.long),
        y_bus=torch.tensor([sc.y_bus], dtype=torch.long),
        severity=torch.tensor([sc.severity], dtype=torch.float32),
    )
    d.topology = sc.topology
    d.provenance = dict(sc.provenance)
    d.phys_edge_index = torch.tensor(grid.phys_edge_index)  # yalnız elektriksel kenarlar
    return d


def build_dataset(scenarios: list[Scenario], grid: Grid,
                  stats: NetworkStats | None = None) -> tuple[list[Data], NetworkStats]:
    if stats is None:
        stats = healthy_stats(scenarios)
    return [to_graph_sample(s, grid, stats) for s in scenarios], stats


def collate(samples: list[Data]):
    """Aynı topolojiden örnekleri tek batch'e yığar.

    Dönen: x [B,N,T,C], residual [B,N,T], edge_index (paylaşılan), edge_attr,
    y_type [B], y_bus [B], severity [B].
    """
    assert len({s.topology for s in samples}) == 1, "batch tek topolojiden olmalı"
    x = torch.stack([s.x for s in samples])
    res = torch.stack([s.residual for s in samples])
    return dict(
        x=x, residual=res,
        sensor_mask=torch.stack([s.sensor_mask for s in samples]),
        res_valid=torch.stack([s.res_valid for s in samples]),
        edge_index=samples[0].edge_index, edge_attr=samples[0].edge_attr,
        phys_edge_index=samples[0].phys_edge_index,
        y_type=torch.cat([s.y_type for s in samples]),
        y_bus=torch.cat([s.y_bus for s in samples]),
        severity=torch.cat([s.severity for s in samples]),
    )
