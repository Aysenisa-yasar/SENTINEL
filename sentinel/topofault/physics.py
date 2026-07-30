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
    # aux kaybı yalnızca residüelin ölçülebildiği düğümlerde: geçersiz düğümde
    # hedef bilinmez, sahte 0 hedefi modele öğretilmemeli
    valid = batch["res_valid"]
    aux = ((out["res_pred"] - res_peak) ** 2 * valid).sum() / valid.sum().clamp(min=1)

    # yumuşatma ve destek YALNIZ elektriksel kenarlar üzerinden: normalde-açık
    # ayırıcı hatların Ybus bağlaşımı sıfırdır, residüel oradan yayılamaz
    pei = batch.get("phys_edge_index", batch["edge_index"])
    # destek: geçerli residüeli olan ya da 1-hop elektriksel komşusunda olan
    # düğümler — fizik hedefi yalnız bu küme üzerinde tanımlıdır
    support = smooth_on_graph(valid, pei) > 0                          # [B, N]
    # örnek yalnız, etiket düğümüne residüel bilgisi ulaşabiliyorsa fizik
    # hedefine katılır; aksi hâlde soft-hedef gürültüden uydurma olur ve
    # konum kaybıyla çelişir (aux'taki geçerlilik ilkesinin örnek düzeyi)
    informed = support.gather(1, batch["y_bus"].clamp(min=0).unsqueeze(1)).squeeze(1)
    faulty = (batch["y_type"] > 0) & informed
    if faulty.any():
        smoothed = smooth_on_graph(res_peak, pei)
        # desteksiz düğümler softmax'tan düşürülür: sahte-0 residüel, negatif
        # z-skorlu GERÇEK ölçümlerin üzerine sıralanamaz ve hedef kütlesi alamaz
        s_masked = smoothed[faulty].masked_fill(~support[faulty], -1e9)
        soft_target = F.softmax(s_masked / tau, dim=1)
        logits = out["loc_logits"][faulty].masked_fill(~support[faulty], -1e9)
        logp = F.log_softmax(logits, dim=1)
        consistency = -(soft_target * logp.clamp(min=-1e9)).sum(dim=1).mean()
    else:
        consistency = torch.zeros((), device=res_peak.device)
    return aux + consistency


def constraint_violation_rate(loc_probs: torch.Tensor, residual: torch.Tensor,
                              y_type: torch.Tensor,
                              edge_index: torch.Tensor | None = None,
                              res_valid: torch.Tensor | None = None,
                              y_bus: torch.Tensor | None = None,
                              top_k: int = 3) -> tuple[float, int]:
    """H4 metriği: tahmin edilen kaynak, residüelin en yüksek olduğu ilk k düğüm
    arasında değilse 'fiziksel kısıt ihlali' sayılır. Döner: (oran, n_örneklem).

    Kısmi gözlenebilirlik sınırı: yumuşatma maskeli arıza düğümünü KURTARAMAZ
    (düğüm ve tüm 1-hop topu res-geçersizdir); bu örneklerde metrik model
    kalitesini değil kapsama piyangosunu ölçer. Bu yüzden örneklem, etiket
    düğümünde residüel bilgisi bulunabilen (destekli) arızalı örneklerle
    sınırlanır ve desteksiz düğümler sıralamadan düşürülür — sahte-0 'bilinmeyen'
    residüel, gerçek ölçümlerin üzerine sıralanamaz. edge_index elektriksel
    (Ybus tabanlı) kenar kümesi olmalıdır; normalde-açık ayırıcı hatlardan
    residüel yayılamaz.
    """
    faulty = y_type > 0
    r = residual.mean(dim=-1)
    if edge_index is not None:
        r = smooth_on_graph(r, edge_index)
    if res_valid is not None and edge_index is not None:
        support = smooth_on_graph(res_valid, edge_index) > 0
        if y_bus is not None:
            informed = support.gather(1, y_bus.clamp(min=0).unsqueeze(1)).squeeze(1)
            faulty = faulty & informed
        r = r.masked_fill(~support, -1e9)
    if not faulty.any():
        return 0.0, 0
    pred = loc_probs[faulty].argmax(dim=1)
    res_rank = r[faulty].argsort(dim=1, descending=True)[:, :top_k]
    ok = (res_rank == pred[:, None]).any(dim=1)
    return float((~ok).float().mean()), int(faulty.sum())
