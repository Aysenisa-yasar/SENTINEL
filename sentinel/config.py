"""Merkezî yapılandırma."""
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
OUT_DIR = ROOT / "outputs"


@dataclass
class SimConfig:
    T: int = 24                  # zaman penceresi uzunluğu (adım)
    fault_onset_range: tuple = (8, 16)
    n_train: int = 400
    n_val: int = 100
    n_test: int = 160
    n_unseen: int = 120          # görülmemiş topoloji test senaryoları
    # sınıf dağılımı (train): nadir sınıf (phase_imbalance) kasıtlı az
    train_class_weights: tuple = (0.25, 0.25, 0.25, 0.22, 0.03)
    eval_class_weights: tuple = (0.2, 0.2, 0.2, 0.2, 0.2)
    noise_vm: float = 0.0005     # pu (PMU sınıfı ölçüm gürültüsü)
    noise_va: float = 0.02       # derece
    noise_pq: float = 0.01       # bağıl
    # kısmi gözlenebilirlik: senaryo başına sensör kapsama oranı bu seviyelerden
    # örneklenir; trafo merkezi (ext_grid) barası her zaman ölçülüdür
    sensor_coverage_levels: tuple = (0.3, 0.5, 0.7, 1.0)
    # üç fazlı dengesiz simülasyon
    phase_jitter: float = 0.18   # fazlar arası doğal yük eşitsizliği (std)
    fault_headroom: float = 0.55 # IEC 60909 tabanlı yakınsama sınırının kullanılan oranı
    seed: int = 42


@dataclass
class ModelConfig:
    hidden: int = 64
    gnn_layers: int = 2
    dropout: float = 0.15
    temporal: bool = True        # GRU zamansal kodlayıcı (ablasyon anahtarı)
    physics_weight: float = 0.5  # fizik kaybı ağırlığı (0 → kapalı)
    use_residual_input: bool = True  # Kirchhoff residüeli 5. girdi kanalı (fizik gömme)
    phys_tau: float = 1.5        # fizik soft-hedef sıcaklığı
    loc_weight: float = 2.0
    sev_weight: float = 0.2


@dataclass
class TrainConfig:
    epochs: int = 60
    batch_size: int = 16
    lr: float = 2e-3
    weight_decay: float = 1e-5
    mc_dropout_samples: int = 20
    seed: int = 42


@dataclass
class VAEConfig:
    latent: int = 16
    hidden: int = 128
    epochs: int = 250
    lr: float = 1e-3
    beta: float = 0.5            # KL ağırlığı
    n_generate_per_class: int = 120
    quality_threshold: float = 0.55
    seed: int = 42
