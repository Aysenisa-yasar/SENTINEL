"""FaultVerse — koşullu VAE (rapor §5.1).

Arıza düğümünün [T, 4] ölçüm penceresini öğrenir; arıza türü + şiddete koşullu
olarak yeni, gerçekçi arıza sinyalleri üretir. Sinyaller z-skorlu ölçüm uzayında
üretilir ve doğrudan graf düğümüne enjekte edilebilir (veri sözleşmesi).
"""
import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F

from ..config import VAEConfig

N_FAULT_TYPES = 4   # sınıf 1..4 (sağlıklı hariç)
COND_DIM = N_FAULT_TYPES + 1  # one-hot tür + şiddet


def make_condition(y_type: torch.Tensor, severity: torch.Tensor) -> torch.Tensor:
    onehot = F.one_hot(y_type - 1, N_FAULT_TYPES).float()
    return torch.cat([onehot, severity.unsqueeze(1)], dim=1)


class ConditionalVAE(nn.Module):
    def __init__(self, cfg: VAEConfig, T: int, channels: int = 4):
        super().__init__()
        self.T, self.C = T, channels
        d = T * channels
        h, z = cfg.hidden, cfg.latent
        self.enc = nn.Sequential(nn.Linear(d + COND_DIM, h), nn.ReLU(),
                                 nn.Linear(h, h), nn.ReLU())
        self.mu = nn.Linear(h, z)
        self.logvar = nn.Linear(h, z)
        self.dec = nn.Sequential(nn.Linear(z + COND_DIM, h), nn.ReLU(),
                                 nn.Linear(h, h), nn.ReLU(), nn.Linear(h, d))

    def encode(self, x, cond):
        e = self.enc(torch.cat([x.flatten(1), cond], dim=1))
        return self.mu(e), self.logvar(e)

    def decode(self, z, cond):
        return self.dec(torch.cat([z, cond], dim=1)).view(-1, self.T, self.C)

    def forward(self, x, cond):
        mu, logvar = self.encode(x, cond)
        std = torch.exp(0.5 * logvar)
        z = mu + std * torch.randn_like(std)
        return self.decode(z, cond), mu, logvar


def train_vae(signals: torch.Tensor, y_type: torch.Tensor, severity: torch.Tensor,
              cfg: VAEConfig, verbose: bool = True) -> ConditionalVAE:
    """signals: [S, T, 4] gerçek arızalı düğüm pencereleri (z-skorlu)."""
    torch.manual_seed(cfg.seed)
    model = ConditionalVAE(cfg, T=signals.shape[1], channels=signals.shape[2])
    opt = torch.optim.Adam(model.parameters(), lr=cfg.lr)
    cond = make_condition(y_type, severity)
    for epoch in range(cfg.epochs):
        model.train()
        recon, mu, logvar = model(signals, cond)
        rec_loss = F.mse_loss(recon, signals)
        kl = -0.5 * torch.mean(1 + logvar - mu.pow(2) - logvar.exp())
        loss = rec_loss + cfg.beta * kl
        opt.zero_grad(); loss.backward(); opt.step()
        if verbose and epoch % 50 == 0:
            print(f"  vae epoch {epoch:3d}  rec {rec_loss:.4f}  kl {kl:.4f}")
    model.eval()
    return model


@torch.no_grad()
def generate(model: ConditionalVAE, fault_type: int, n: int, cfg: VAEConfig,
             rng: np.random.Generator) -> tuple[torch.Tensor, torch.Tensor]:
    """Hedef sınıf için n sentetik sinyal ve şiddet örnekler."""
    sev = torch.tensor(rng.uniform(0.5, 2.5, n), dtype=torch.float32)
    yt = torch.full((n,), fault_type, dtype=torch.long)
    z = torch.randn(n, model.mu.out_features)
    sig = model.decode(z, make_condition(yt, sev))
    return sig, sev
