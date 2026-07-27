"""Fizik-bilgili kayıp (PINN, rapor §5.2 ve H4).

İki bileşen:
    1. Residüel-öngörü (aux): modelin düğüm gömüsünden Kirchhoff residüelini
       tahmin etmesi istenir — gömüler fiziksel tutarsızlık bilgisini taşımak
       zorunda kalır.
    2. Fizik soft-hedefi: arızalı örneklerde konumlandırma dağılımı, ölçümlerden
       hesaplanan residüel dağılımıyla (softmax(r/τ)) tutarlı olmaya itilir —
       fiziksel olarak imkânsız düğümlere olasılık atamak cezalandırılır.
"""
import torch
import torch.nn.functional as F


def smooth_on_graph(r: torch.Tensor, edge_index: torch.Tensor,
                    alpha: float = 0.5) -> torch.Tensor:
    """Residüeli 1-hop komşulara yayar: r' = r + α·A·r.

    Neden: hat kopmasında residüel yalnızca beslemenin kaynak-tarafı ucunda
    tepelenir, etiket ise enerjisiz kalan uçtadır — yumuşatma iki ucu da
    kapsayarak fizik hedefi ile etiketin çelişmesini önler.
    """
    src, dst = edge_index
    out = r.clone()
    out.index_add_(1, dst, alpha * r[:, src])
    return out


def physics_loss(out: dict, batch: dict, tau: float) -> torch.Tensor:
    # top-8 ortalaması: tam ortalama geç başlayan arızayı seyreltir, tek tepe
    # gürültüye duyarlı — en yüksek 8 adımın ortalaması ikisinin dengesi
    res_peak = batch["residual"].topk(8, dim=-1).values.mean(dim=-1)  # [B, N]
    aux = F.mse_loss(out["res_pred"], res_peak)

    faulty = batch["y_type"] > 0
    if faulty.any():
        smoothed = smooth_on_graph(res_peak, batch["edge_index"])
        soft_target = F.softmax(smoothed[faulty] / tau, dim=1)
        logp = F.log_softmax(out["loc_logits"][faulty], dim=1)
        consistency = -(soft_target * logp).sum(dim=1).mean()
    else:
        consistency = torch.zeros((), device=res_peak.device)
    return aux + consistency


def constraint_violation_rate(loc_probs: torch.Tensor, residual: torch.Tensor,
                              y_type: torch.Tensor, top_k: int = 3) -> float:
    """H4 metriği: tahmin edilen kaynak, residüelin en yüksek olduğu ilk k düğüm
    arasında değilse 'fiziksel kısıt ihlali' sayılır (arızalı örneklerde)."""
    faulty = y_type > 0
    if not faulty.any():
        return 0.0
    pred = loc_probs[faulty].argmax(dim=1)
    res_rank = residual[faulty].mean(dim=-1).argsort(dim=1, descending=True)[:, :top_k]
    ok = (res_rank == pred[:, None]).any(dim=1)
    return float((~ok).float().mean())
