"""Deney yardımcıları: bir model varyantını eğit ve tüm bölmelerde ölç."""
from ..config import ModelConfig, TrainConfig
from ..topofault.train import predict, train_model
from .metrics import evaluate


def train_and_eval(train_set, val_set, eval_sets: dict, mcfg: ModelConfig,
                   tcfg: TrainConfig, verbose: bool = False):
    """eval_sets: {"test": [...], "unseen": [...]} → bölme başına metrik sözlüğü."""
    model = train_model(train_set, val_set, mcfg, tcfg, verbose=verbose)
    results = {}
    for name, samples in eval_sets.items():
        results[name] = evaluate(predict(model, samples), samples)
    return model, results
