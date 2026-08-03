"""A→B enjeksiyon hattı (rapor §5.3, ileri akış).

FaultVerse'in ürettiği z-skorlu sinyal, sağlıklı bir gerçek senaryonun kopyasında
hedef düğüme yazılır; etkisi komşulara mesafeyle sönümlenerek yayılır (gerilim
çökmesi fiziği: 1-hop %35, 2-hop %12). Kirchhoff residüeli arıza düğümünde
tepelenecek şekilde sentezlenir. Her örnek köken (provenance) kaydı taşır.
"""
import torch
from torch_geometric.data import Data


def hop_neighbors(edge_index: torch.Tensor, n_nodes: int):
    adj = [set() for _ in range(n_nodes)]
    for s, d in edge_index.t().tolist():
        adj[s].add(d)
    one = [sorted(a) for a in adj]
    two = []
    for i in range(n_nodes):
        second = set()
        for nb in adj[i]:
            second |= adj[nb]
        second -= adj[i] | {i}
        two.append(sorted(second))
    return one, two


def inject(base: Data, signal: torch.Tensor, fault_bus: int, y_type: int,
           severity: float, quality: float, one_hop, two_hop) -> Data:
    """Sağlıklı temel örneğe sentetik arıza sinyali enjekte eder."""
    x = base.x.clone()
    delta = signal - x[fault_bus]                       # [T, C]
    x[fault_bus] = signal
    for nb in one_hop[fault_bus]:
        x[nb] = x[nb] + 0.35 * delta
    for nb in two_hop[fault_bus]:
        x[nb] = x[nb] + 0.12 * delta

    res = base.residual.clone()
    mag = delta.abs().mean(dim=1)                       # [T]
    # residüel YALNIZ arıza düğümünde tepelenir: gizli-yük arızasında komşu
    # baraların ölçümleri gerçek güç akışını sağlar, residüelleri gürültü
    # seviyesinde kalır — komşulara sentetik hale eklemek gerçek veride var
    # olmayan bir konum ipucu üretirdi (fizik kaybı yayılımı zaten yapar)
    res[fault_bus] = res[fault_bus] + 2.5 * mag

    # temel örneğin sensör maskesi korunur: maskeli düğüme yazılan sinyal
    # gözlemde kaybolur (arıza yalnızca ölçülen komşulardan izlenir) ve
    # residüel yalnızca geçerli düğümlerde kalır — gerçek veriyle aynı sözleşme
    x[base.sensor_mask < 0.5] = 0.0
    res = res * base.res_valid[:, None]

    d = Data(x=x, edge_index=base.edge_index, edge_attr=base.edge_attr,
             residual=res,
             sensor_mask=base.sensor_mask.clone(),
             res_valid=base.res_valid.clone(),
             y_type=torch.tensor([y_type], dtype=torch.long),
             y_bus=torch.tensor([fault_bus], dtype=torch.long),
             severity=torch.tensor([severity], dtype=torch.float32))
    d.topology = base.topology
    d.provenance = {"source": "synthetic", "quality": quality,
                    "target_class": y_type, "severity": severity,
                    "coverage": float(base.provenance.get("coverage", 1.0))}
    d.phys_edge_index = base.phys_edge_index
    return d
