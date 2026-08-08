"""TopoFault eğitim döngüsü, kayıp bileşimi ve MC-dropout belirsizliği."""
import numpy as np
import torch
import torch.nn.functional as F

from ..config import ModelConfig, TrainConfig
from ..data.dataset import collate
from .model import TopoFault
from .physics import physics_loss, smooth_on_graph


def model_input(model: TopoFault, batch: dict) -> torch.Tensor:
    """Kanal düzeni: [6 ölçüm, sensör_maskesi (+ residüel, residüel_geçerlilik)]."""
    x = batch["x"]
    B, N, T, _ = x.shape
    mask_ch = batch["sensor_mask"][:, :, None, None].expand(B, N, T, 1)
    x = torch.cat([x, mask_ch], dim=-1)
    if model.cfg.use_residual_input:
        valid_ch = batch["res_valid"][:, :, None, None].expand(B, N, T, 1)
        x = torch.cat([x, batch["residual"].unsqueeze(-1), valid_ch], dim=-1)
    return x


def res_prior(model: TopoFault, batch: dict) -> torch.Tensor | None:
    """Konum kafası için fizik ön-bilgisi: yumuşatılmış residüel tepesi.

    Yalnız elektriksel kenarlarda yayılır (açık ayırıcılardan sızmaz) ve
    geçersiz düğümlerde residüel zaten sıfırlanmıştır. Fizik gömme kapalı
    varyantlarda (ablasyon) verilmez — ablasyon semantiği korunur.
    """
    if not model.cfg.use_residual_input:
        return None
    res_peak = batch["residual"].topk(8, dim=-1).values.mean(dim=-1)   # [B, N]
    pei = batch.get("phys_edge_index", batch["edge_index"])
    return smooth_on_graph(res_peak, pei)


def total_loss(out: dict, batch: dict, mcfg: ModelConfig) -> torch.Tensor:
    loss = F.cross_entropy(out["type_logits"], batch["y_type"])
    faulty = batch["y_type"] > 0
    if faulty.any():
        loss = loss + mcfg.loc_weight * F.cross_entropy(
            out["loc_logits"][faulty], batch["y_bus"][faulty])
        loss = loss + mcfg.sev_weight * F.mse_loss(
            out["severity"][faulty], batch["severity"][faulty])
    if mcfg.physics_weight > 0:
        loss = loss + mcfg.physics_weight * physics_loss(out, batch, mcfg.phys_tau)
    return loss


def iterate_batches(samples, batch_size, rng=None):
    """Örnekleri topolojiye göre gruplayıp batch üretir (collate tek topoloji
    ister). Tek-topoloji listede sıra ve davranış eskisiyle birebir aynıdır;
    karışık listede rng verilmese bile batch'ler topoloji gruplarına ayrılır
    (predict/evaluate hizası için karışık listeyi sıralı tüketme varsayımına
    dayanma — değerlendirme setleri tek topolojidir)."""
    groups: dict = {}
    for j, s in enumerate(samples):
        groups.setdefault(s.topology, []).append(j)
    batches = []
    for idx_list in groups.values():
        idx = np.array(idx_list)
        if rng is not None:
            rng.shuffle(idx)
        for i in range(0, len(idx), batch_size):
            batches.append(idx[i:i + batch_size])
    if rng is not None:
        rng.shuffle(batches)
    for b in batches:
        yield collate([samples[j] for j in b])


def train_model(train_set, val_set, mcfg: ModelConfig, tcfg: TrainConfig,
                verbose: bool = True) -> TopoFault:
    torch.manual_seed(tcfg.seed)
    rng = np.random.default_rng(tcfg.seed)
    model = TopoFault(mcfg)
    opt = torch.optim.AdamW(model.parameters(), lr=tcfg.lr,
                            weight_decay=tcfg.weight_decay)
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, T_max=tcfg.epochs)
    best_val, best_state = float("inf"), None

    for epoch in range(tcfg.epochs):
        model.train()
        tr_loss, nb = 0.0, 0
        for batch in iterate_batches(train_set, tcfg.batch_size, rng):
            out = model(model_input(model, batch), batch["edge_index"], batch["edge_attr"],
                        res_prior=res_prior(model, batch))
            loss = total_loss(out, batch, mcfg)
            opt.zero_grad()
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 5.0)
            opt.step()
            tr_loss += float(loss.detach()); nb += 1
        sched.step()

        model.eval()
        with torch.no_grad():
            v_loss, vb = 0.0, 0
            for batch in iterate_batches(val_set, tcfg.batch_size):
                out = model(model_input(model, batch), batch["edge_index"], batch["edge_attr"],
                        res_prior=res_prior(model, batch))
                v_loss += float(total_loss(out, batch, mcfg)); vb += 1
            v_loss /= max(vb, 1)
        if v_loss < best_val:
            best_val = v_loss
            best_state = {k: v.clone() for k, v in model.state_dict().items()}
        if verbose and (epoch % 10 == 0 or epoch == tcfg.epochs - 1):
            print(f"  epoch {epoch:3d}  train {tr_loss / max(nb,1):.4f}  val {v_loss:.4f}")

    if best_state is not None:
        model.load_state_dict(best_state)
    return model


@torch.no_grad()
def predict(model: TopoFault, samples, batch_size: int = 16) -> dict:
    """Deterministik tahmin: tür/yer olasılıkları ve şiddet."""
    model.eval()
    outs = {k: [] for k in ["type_probs", "loc_probs", "severity", "res_pred"]}
    for batch in iterate_batches(samples, batch_size):
        o = model(model_input(model, batch), batch["edge_index"], batch["edge_attr"],
                        res_prior=res_prior(model, batch))
        outs["type_probs"].append(F.softmax(o["type_logits"], dim=1))
        outs["loc_probs"].append(F.softmax(o["loc_logits"], dim=1))
        outs["severity"].append(o["severity"])
        outs["res_pred"].append(o["res_pred"])
    return {k: torch.cat(v) for k, v in outs.items()}


@torch.no_grad()
def predict_with_uncertainty(model: TopoFault, samples, n_samples: int = 20,
                             batch_size: int = 16) -> dict:
    """MC-dropout: dropout açık n geçiş → ortalama olasılık + standart sapma."""
    model.train()  # dropout aktif kalsın
    type_runs, loc_runs = [], []
    for _ in range(n_samples):
        tp, lp = [], []
        for batch in iterate_batches(samples, batch_size):
            o = model(model_input(model, batch), batch["edge_index"], batch["edge_attr"],
                        res_prior=res_prior(model, batch))
            tp.append(F.softmax(o["type_logits"], dim=1))
            lp.append(F.softmax(o["loc_logits"], dim=1))
        type_runs.append(torch.cat(tp))
        loc_runs.append(torch.cat(lp))
    model.eval()
    type_stack = torch.stack(type_runs)   # [S, B, 5]
    loc_stack = torch.stack(loc_runs)     # [S, B, N]
    return dict(
        type_probs=type_stack.mean(0), type_std=type_stack.std(0),
        loc_probs=loc_stack.mean(0), loc_std=loc_stack.std(0),
    )
