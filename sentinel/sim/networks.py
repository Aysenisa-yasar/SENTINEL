"""Şebeke tanımları ve topoloji/Ybus çıkarımı.

Eğitim topolojisi: IEEE 33-bus (case33bw) — radyal dağıtım şebekesi.
Görülmemiş (inductive) topoloji: CIGRE MV — eğitimde hiç kullanılmaz.
"""
from dataclasses import dataclass

import numpy as np
import pandapower as pp
import pandapower.networks as pn


@dataclass
class Grid:
    """Bir şebekenin dijital ikizi: pandapower ağı + graf gösterimi + nominal Ybus."""
    name: str
    net: object                 # pandapower net
    edge_index: np.ndarray      # [2, E] yönsüz kenarlar (iki yönlü çoğaltılmış)
    edge_attr: np.ndarray       # [E, 4] (r_ohm, x_ohm, uzunluk_km, trafo_mu)
    ybus: np.ndarray            # [N, N] nominal karmaşık admitans (ppc sırasında)
    ppc_index: np.ndarray       # pandapower bus -> ppc satır indeksi
    base_mva: float
    phys_edge_index: np.ndarray = None  # [2, Ep] YALNIZ elektriksel (Ybus) kenarlar

    @property
    def n_nodes(self) -> int:
        return len(self.net.bus)

    def candidate_fault_buses(self) -> np.ndarray:
        """Arıza uygulanabilecek baralar: ext_grid barası hariç hepsi."""
        slack = set(self.net.ext_grid.bus.values)
        return np.array([b for b in self.net.bus.index if b not in slack])

    def residual_validity(self, sensor_mask: np.ndarray) -> np.ndarray:
        """r_i'nin ölçümlerden hesaplanabildiği düğümler (kısmi gözlenebilirlik).

        r_i şunların tamamı ölçülüyorsa tanımlıdır: i'nin gerilimi, i'nin tüm
        elektriksel komşularının gerilimi ve i'ye düşen güç enjeksiyonunun
        tamamı. Gerilim için fused baralardan biri yeterlidir (aynı gerilimi
        paylaşırlar); güç için fused baraların hepsi gerekir (enjeksiyonlar
        toplanır). Geçersiz düğümde residüel modele verilmez — böylece maskeli
        ölçümden bilgi sızmaz.
        """
        obs = sensor_mask.astype(bool)
        idx = self.ppc_index
        n_ppc = self.ybus.shape[0]
        v_known = np.zeros(n_ppc, dtype=bool)
        np.logical_or.at(v_known, idx, obs)
        s_known = np.ones(n_ppc, dtype=bool)
        np.logical_and.at(s_known, idx, obs)
        adj = np.abs(self.ybus) > 1e-9
        np.fill_diagonal(adj, False)
        nb_ok = ~(adj & ~v_known[None, :]).any(axis=1)
        return (v_known & s_known & nb_ok)[idx].astype(np.float32)


def _build_graph(net) -> tuple[np.ndarray, np.ndarray]:
    """Hat + trafolardan iki yönlü kenar listesi ve kenar öznitelikleri üretir."""
    bus_pos = {b: i for i, b in enumerate(net.bus.index)}
    src, dst, attr = [], [], []
    for _, ln in net.line.iterrows():
        i, j = bus_pos[ln.from_bus], bus_pos[ln.to_bus]
        a = [ln.r_ohm_per_km * ln.length_km, ln.x_ohm_per_km * ln.length_km, ln.length_km, 0.0]
        src += [i, j]; dst += [j, i]; attr += [a, a]
    for _, tr in net.trafo.iterrows():
        i, j = bus_pos[tr.hv_bus], bus_pos[tr.lv_bus]
        a = [0.0, float(tr.vk_percent) / 100.0, 0.0, 1.0]
        src += [i, j]; dst += [j, i]; attr += [a, a]
    return np.array([src, dst], dtype=np.int64), np.array(attr, dtype=np.float32)


def _nominal_ybus(net) -> tuple[np.ndarray, np.ndarray, float]:
    """Sağlıklı durumda güç akışı çözüp nominal Ybus'ı çıkarır.

    Açık ayırıcılar (normalde-açık ring hatları) pandapower'da ölçülemeyen
    yardımcı (aux) baralara bağlanır. Bu açık uçlu dallar nominal Ybus'ta
    bırakılırsa, ölçüm vektöründe aux bara gerilimi bilinmediği için ayırıcı
    uçlarında dev sahte residüel oluşur. Çözüm: ölçülen baralardan aux baralara
    giden dallar Ybus'tan çıkarılır (Y_ii += Y_ij, Y_ij = 0) — sensör modeli
    açık uçlu stub'ları görmez.
    """
    pp.runpp(net, numba=False)
    ybus = np.asarray(net._ppc["internal"]["Ybus"].todense()).copy()
    lookup = net._pd2ppc_lookups["bus"]
    ppc_index = np.array([lookup[b] for b in net.bus.index], dtype=np.int64)

    n_ppc = ybus.shape[0]
    aux = np.setdiff1d(np.arange(n_ppc), ppc_index)
    if len(aux):
        for i in np.unique(ppc_index):
            coupled = aux[np.abs(ybus[i, aux]) > 1e-9]
            if len(coupled):
                ybus[i, i] += ybus[i, coupled].sum()
                ybus[i, coupled] = 0.0
                ybus[coupled, i] = 0.0
    return ybus, ppc_index, float(net._ppc["baseMVA"])


def _physics_edges(ybus: np.ndarray, ppc_index: np.ndarray) -> np.ndarray:
    """Nominal Ybus'tan YALNIZ elektriksel kenarları çıkarır (yerel bara indeksli).

    _build_graph tüm hat tablosunu kullanır — normalde-AÇIK ayırıcı hatları da
    içerir; bunların Ybus bağlaşımı sıfırdır ve residüel bu kenarlardan fiziksel
    olarak yayılamaz. Fizik amaçlı yumuşatma (kayıp soft-hedefi, H4 metriği)
    bu elektriksel kenar kümesini kullanmalıdır. Fused baralar (aynı ppc düğümü)
    elektriksel olarak özdeştir, birbirine bağlanır.
    """
    adj = np.abs(ybus) > 1e-9
    np.fill_diagonal(adj, False)
    n = len(ppc_index)
    src, dst = [], []
    for i in range(n):
        for j in range(n):
            if i != j and (adj[ppc_index[i], ppc_index[j]]
                           or ppc_index[i] == ppc_index[j]):
                src.append(i)
                dst.append(j)
    return np.array([src, dst], dtype=np.int64)


def load_grid(name: str) -> Grid:
    if name == "ieee33":
        net = pn.case33bw()
    elif name == "cigre_mv":
        net = pn.create_cigre_network_mv(with_der=False)
    else:
        raise ValueError(f"bilinmeyen şebeke: {name}")
    edge_index, edge_attr = _build_graph(net)
    ybus, ppc_index, base_mva = _nominal_ybus(net)
    return Grid(name=name, net=net, edge_index=edge_index, edge_attr=edge_attr,
                ybus=ybus, ppc_index=ppc_index, base_mva=base_mva,
                phys_edge_index=_physics_edges(ybus, ppc_index))
