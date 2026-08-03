"""TopoFault — fizik-bilgili uzay-zamansal graf sinir ağı.

Mimari (rapor §5.2):
    1. Zamansal kodlayıcı: her düğümün [T, C] ölçüm penceresi GRU ile özetlenir
       (ablasyonda kapatılırsa zaman ortalaması + MLP kullanılır).
    2. Uzamsal katmanlar: GATv2 (kenar öznitelikli dikkat) mesaj geçişi —
       arızanın komşulara yayılan etkisi düğümler arası ilişkiyle çözülür.
    3. Kafalar: arıza türü (graf), arıza yeri (düğüm softmax), şiddet (graf),
       residüel-öngörü (düğüm; fizik tutarlılık kafası).

Inductive: model düğüm sayısından bağımsızdır; görülmemiş topolojide aynen çalışır.
"""
import torch
import torch.nn as nn
import torch.nn.functional as F
from torch_geometric.nn import GATv2Conv

from ..config import ModelConfig

NUM_TYPES = 5


class TopoFault(nn.Module):
    def __init__(self, cfg: ModelConfig):
        super().__init__()
        self.cfg = cfg
        # kanallar: 6 ölçüm (|V1|, ∠V1, P, Q, V2/V1, V0/V1) + sensör maskesi
        # (+ residüel ve residüel-geçerlilik, fizik gömme açıksa)
        in_ch = 7 + 2 * int(cfg.use_residual_input)
        h = cfg.hidden
        if cfg.temporal:
            self.encoder = nn.GRU(in_ch, h, batch_first=True)
        else:
            self.encoder = nn.Sequential(nn.Linear(in_ch, h), nn.ReLU(), nn.Linear(h, h))
        self.convs = nn.ModuleList([
            GATv2Conv(h, h, heads=4, concat=False, edge_dim=4, dropout=cfg.dropout)
            for _ in range(cfg.gnn_layers)
        ])
        self.norms = nn.ModuleList([nn.LayerNorm(h) for _ in range(cfg.gnn_layers)])
        self.dropout = nn.Dropout(cfg.dropout)
        self.type_head = nn.Linear(h, NUM_TYPES)
        self.loc_head = nn.Linear(h, 1)
        self.sev_head = nn.Sequential(nn.Linear(h, 1), nn.Softplus())
        self.res_head = nn.Linear(h, 1)   # fizik: düğüm residüel öngörüsü
        # fizik ön-bilgisi: residüel tepesi konum için güçlü bir işarettir
        # (ham sinyalde hit@1 %75-100 ölçüldü). Öğrenilebilir ölçekle konum
        # logit'ine eklenir; model sinyali sıfırdan keşfetmek yerine düzeltir.
        self.prior_scale = nn.Parameter(torch.tensor(1.0))

    def forward(self, x: torch.Tensor, edge_index: torch.Tensor,
                edge_attr: torch.Tensor, res_prior: torch.Tensor | None = None):
        """x: [B, N, T, C] → sözlük (type_logits, loc_logits, severity, res_pred).

        res_prior: [B, N] yumuşatılmış residüel tepesi (z-uzayı) — verilirse
        konum logit'ine öğrenilebilir ölçekle eklenir (fizik ön-bilgisi).
        """
        B, N, T, C = x.shape
        flat = x.reshape(B * N, T, C)
        if self.cfg.temporal:
            _, hn = self.encoder(flat)
            h = hn[-1]                                    # [B*N, H]
        else:
            h = self.encoder(flat.mean(dim=1))
        h = self.dropout(h)

        # batch için kenarları kopyala (aynı topoloji, indeks kaydırmalı)
        E = edge_index.shape[1]
        offsets = (torch.arange(B, device=x.device) * N).repeat_interleave(E)
        ei = edge_index.repeat(1, B) + offsets
        ea = edge_attr.repeat(B, 1)

        for conv, norm in zip(self.convs, self.norms):
            h = norm(h + F.relu(conv(h, ei, ea)))         # artık bağlantı
            h = self.dropout(h)

        hb = h.view(B, N, -1)
        pooled = hb.mean(dim=1)                           # [B, H]
        loc = self.loc_head(hb).squeeze(-1)               # [B, N]
        if res_prior is not None:
            loc = loc + self.prior_scale * res_prior
        return dict(
            type_logits=self.type_head(pooled),           # [B, 5]
            loc_logits=loc,
            severity=self.sev_head(pooled).squeeze(-1),   # [B]
            res_pred=self.res_head(hb).squeeze(-1),       # [B, N]
        )
