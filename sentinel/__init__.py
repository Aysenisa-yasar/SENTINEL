"""SENTINEL — Sentetik Destekli, Fizik-Bilgili Şebeke Arıza Teşhis Platformu.

Modüller:
    sim        — pandapower tabanlı şebeke ve arıza senaryosu simülasyonu
    data       — veri sözleşmesi ve graf veri seti
    faultverse — Modül A: koşullu VAE ile sentetik sinyal üretimi + kalite skoru
    topofault  — Modül B: fizik-bilgili uzay-zamansal GNN ile teşhis/konumlandırma
    integrate  — A→B enjeksiyon hattı ve kapalı döngü geri besleme
    evalx      — ablasyon, TSTR, inductive değerlendirme ve figürler
"""

__version__ = "0.1.0"

FAULT_CLASSES = [
    "healthy",          # 0 — arıza yok
    "short_circuit",    # 1 — kısa devre (gerilim çökmesi)
    "line_outage",      # 2 — hat kopması
    "overload",         # 3 — aşırı yük (rampa)
    "phase_imbalance",  # 4 — faz dengesizliği (nadir sınıf)
]
RARE_CLASSES = [4]
