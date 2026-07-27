"""Rapor figürleri (matplotlib, dosyaya kaydedilir)."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import networkx as nx
import numpy as np

from .. import FAULT_CLASSES

CLASS_TR = ["Sağlıklı", "Kısa devre", "Hat kopması", "Aşırı yük", "Faz dengesizliği"]


def fig_per_class_f1(f1_before: dict, f1_after: dict, path, rare=(4,)):
    classes = sorted(set(f1_before) | set(f1_after))
    x = np.arange(len(classes))
    b = [f1_before.get(c, 0) for c in classes]
    a = [f1_after.get(c, 0) for c in classes]
    fig, ax = plt.subplots(figsize=(8, 4.5))
    ax.bar(x - 0.18, b, 0.36, label="Yalnız gerçek", color="#8aa5c4")
    ax.bar(x + 0.18, a, 0.36, label="Gerçek + sentetik", color="#16b985")
    for i, c in enumerate(classes):
        if c in rare:
            ax.annotate("nadir sınıf", (x[i], max(b[i], a[i]) + 0.03),
                        ha="center", fontsize=9, color="#e14a2b")
    ax.set_xticks(x, [CLASS_TR[c] for c in classes], rotation=15)
    ax.set_ylabel("F1")
    ax.set_ylim(0, 1.12)
    ax.set_title("Sentetik artırımın sınıf bazında F1 katkısı (H1)")
    ax.legend()
    fig.tight_layout(); fig.savefig(path, dpi=150); plt.close(fig)


def fig_ablation(results: dict, path):
    """results: {varyant adı: {'test': {...}, 'unseen': {...}}}"""
    names = list(results)
    test_f1 = [results[n]["test"]["type_f1_macro"] for n in names]
    loc = [results[n]["test"]["loc_accuracy"] for n in names]
    x = np.arange(len(names))
    fig, ax = plt.subplots(figsize=(8.5, 4.5))
    ax.bar(x - 0.18, test_f1, 0.36, label="Tür F1 (makro)", color="#2b7fe0")
    ax.bar(x + 0.18, loc, 0.36, label="Konum doğruluğu", color="#ffc24d")
    ax.set_xticks(x, names, rotation=12)
    ax.set_ylim(0, 1.05)
    ax.set_title("Ablasyon: her katmanın katkısı")
    ax.legend()
    fig.tight_layout(); fig.savefig(path, dpi=150); plt.close(fig)


def fig_inductive(results: dict, path):
    names = list(results)
    seen = [results[n]["test"]["loc_accuracy"] for n in names]
    unseen = [results[n]["unseen"]["loc_accuracy"] for n in names]
    x = np.arange(len(names))
    fig, ax = plt.subplots(figsize=(8.5, 4.5))
    ax.bar(x - 0.18, seen, 0.36, label="Eğitim topolojisi (IEEE 33)", color="#2b7fe0")
    ax.bar(x + 0.18, unseen, 0.36, label="Görülmemiş topoloji (CIGRE MV)", color="#e14a2b")
    ax.axhline(0.8, ls="--", c="gray", lw=1)
    ax.text(len(names) - 0.5, 0.815, "KPI ≥ 0.80", fontsize=8, color="gray")
    ax.set_xticks(x, names, rotation=12)
    ax.set_ylim(0, 1.05)
    ax.set_ylabel("Arıza yeri doğruluğu")
    ax.set_title("Inductive genelleme (H2)")
    ax.legend()
    fig.tight_layout(); fig.savefig(path, dpi=150); plt.close(fig)


def fig_quality(per_class_quality: dict, path):
    dims = ["istatistiksel", "spektral", "fiziksel", "cesitlilik", "asagi_akis"]
    labels = ["İstatistiksel", "Spektral", "Fiziksel", "Çeşitlilik", "Aşağı-akış"]
    fig, ax = plt.subplots(figsize=(8.5, 4.5))
    x = np.arange(len(dims))
    w = 0.8 / max(len(per_class_quality), 1)
    for i, (cls, q) in enumerate(sorted(per_class_quality.items())):
        ax.bar(x + i * w - 0.4 + w / 2, [q[d] for d in dims], w,
               label=CLASS_TR[cls])
    ax.axhline(0.55, ls="--", c="gray", lw=1)
    ax.text(4.1, 0.57, "kabul eşiği", fontsize=8, color="gray")
    ax.set_xticks(x, labels)
    ax.set_ylim(0, 1.05)
    ax.set_title("FaultVerse 5 boyutlu sentetik veri kalite skoru")
    ax.legend(fontsize=8)
    fig.tight_layout(); fig.savefig(path, dpi=150); plt.close(fig)


def fig_demo_network(edge_index, loc_probs: np.ndarray, true_bus: int,
                     pred_bus: int, title: str, path):
    g = nx.Graph()
    g.add_edges_from(edge_index.t().tolist())
    pos = nx.kamada_kawai_layout(g)
    fig, ax = plt.subplots(figsize=(8, 6.5))
    nodes = sorted(g.nodes())
    colors = [loc_probs[n] for n in nodes]
    nx.draw_networkx_edges(g, pos, ax=ax, edge_color="#9db4cc", width=1.2)
    sc = nx.draw_networkx_nodes(g, pos, nodelist=nodes, node_color=colors,
                                cmap="YlOrRd", node_size=180, ax=ax)
    nx.draw_networkx_nodes(g, pos, nodelist=[pred_bus], node_color="none",
                           edgecolors="#e14a2b", linewidths=2.5, node_size=320, ax=ax)
    nx.draw_networkx_nodes(g, pos, nodelist=[true_bus], node_color="none",
                           edgecolors="#0a9e73", linewidths=2.5, node_size=460, ax=ax)
    nx.draw_networkx_labels(g, pos, font_size=6, ax=ax)
    plt.colorbar(sc, ax=ax, label="Arıza olasılığı")
    ax.set_title(title + "\n(yeşil halka: gerçek kaynak, kırmızı halka: tahmin)")
    ax.axis("off")
    fig.tight_layout(); fig.savefig(path, dpi=150); plt.close(fig)
