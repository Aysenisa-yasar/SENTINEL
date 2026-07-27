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


def physics_loss(out: dict, batch: dict, tau: float) -> torch.Tensor:
    res_mean = batch["residual"].mean(dim=-1)                 # [B, N] z-skorlu
    aux = F.mse_loss(out["res_pred"], res_mean)

    faulty = batch["y_type"] > 0
    if faulty.any():
        soft_target = F.softmax(res_mean[faulty] / tau, dim=1)
        logp = F.log_softmax(out["loc_logits"][faulty], dim=1)
        consistency = -(soft_target * logp).sum(dim=1).mean()
    else:
        consistency = torch.zeros((), device=res_mean.device)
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
