"""Kapalı döngü geri besleme (rapor §3, geri akış).

TopoFault'un doğrulama kümesindeki sınıf-bazlı F1'i, FaultVerse'in üretim
kotasını belirler: zayıf tanınan sınıflara daha çok sentetik örnek istenir.
"""
import numpy as np


def generation_quota(per_class_f1: dict[int, float], total: int,
                     fault_classes=(1, 2, 3, 4)) -> dict[int, int]:
    """F1'i düşük sınıflara orantılı olarak daha büyük kota ayırır."""
    need = np.array([1.0 - per_class_f1.get(c, 0.0) for c in fault_classes])
    need = np.maximum(need, 0.05)
    share = need / need.sum()
    quota = {c: int(round(total * s)) for c, s in zip(fault_classes, share)}
    return quota
