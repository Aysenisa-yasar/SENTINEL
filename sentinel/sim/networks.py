"""Şebeke tanımları ve topoloji/Ybus çıkarımı.

Eğitim topolojisi: IEEE 33-bus (case33bw) — radyal dağıtım şebekesi.
Görülmemiş (inductive) topoloji: CIGRE MV — eğitimde hiç kullanılmaz.

Şebekeler ÜÇ FAZLI DENGESİZ çözüm (runpp_3ph) için hazırlanır: hatlara
sıfır-bileşen parametreleri, ext_grid'e kısa devre verisi, trafolara vektör
grubu eklenir; dengeli yükler faz bazlı (asymmetric_load) tabloya taşınır.
Arıza şiddeti, IEC 60909 tek-faz kısa devre akımıyla bara bazında ölçeklenir
— böylece "şiddet" parametresi keyfî bir sayı değil, fiziksel bir büyüklüğe
oturur (uzak baralarda aynı şiddet daha küçük akım demektir).
"""
from dataclasses import dataclass

import numpy as np
import pandapower as pp
import pandapower.networks as pn
import pandapower.shortcircuit as shortcircuit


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
    fault_scale: np.ndarray = None      # [N] bara başına arıza güç ölçeği (MW)
    ikss_1ph_ka: np.ndarray = None      # [N] IEC 60909 tek-faz kısa devre akımı
    r2_mask: np.ndarray = None          # [N] 0=trafo barası (r2 güvenilmez)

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


def _prepare_3ph(net):
    """Şebekeyi üç fazlı dengesiz çözüme hazırlar.

    Kaynak şebekelerde (case33bw, CIGRE MV) sıfır-bileşen verisi yoktur.
    Havai hat için yerleşik yaklaşım kullanılır: r0 ≈ 3·r1, x0 ≈ 3·x1,
    c0 ≈ 0,6·c1. Bu bir MODELLEME VARSAYIMIDIR; raporda böyle anılmalıdır.
    """
    for col in ("r0_ohm_per_km", "x0_ohm_per_km", "c0_nf_per_km"):
        if col not in net.line.columns:
            net.line[col] = np.nan
    miss = net.line.r0_ohm_per_km.isna()
    net.line.loc[miss, "r0_ohm_per_km"] = net.line.loc[miss, "r_ohm_per_km"] * 3.0
    net.line.loc[miss, "x0_ohm_per_km"] = net.line.loc[miss, "x_ohm_per_km"] * 3.0
    c1 = np.nan_to_num(np.asarray(
        net.line.loc[miss, "c_nf_per_km"] if "c_nf_per_km" in net.line.columns else 0.0,
        dtype=float))
    net.line.loc[miss, "c0_nf_per_km"] = c1 * 0.6

    # ext_grid: IEC 60909 kısa devre kaynağı (dağıtım fideri için tipik değerler)
    for col, val in [("s_sc_max_mva", 250.0), ("s_sc_min_mva", 150.0),
                     ("rx_max", 0.1), ("rx_min", 0.1),
                     ("x0x_max", 1.0), ("r0x0_max", 0.1),
                     ("x0x_min", 1.0), ("r0x0_min", 0.1)]:
        if col not in net.ext_grid.columns:
            net.ext_grid[col] = val
        else:
            net.ext_grid[col] = net.ext_grid[col].fillna(val)

    if len(net.trafo):
        if "vector_group" not in net.trafo.columns:
            net.trafo["vector_group"] = "Dyn"
        else:
            net.trafo["vector_group"] = net.trafo["vector_group"].fillna("Dyn")
        for col in ("vk0_percent", "vkr0_percent", "mag0_percent", "mag0_rx",
                    "si0_hv_partial"):
            if col not in net.trafo.columns:
                net.trafo[col] = np.nan
        net.trafo["vk0_percent"] = net.trafo["vk0_percent"].fillna(net.trafo.vk_percent)
        net.trafo["vkr0_percent"] = net.trafo["vkr0_percent"].fillna(net.trafo.vkr_percent)
        net.trafo["mag0_percent"] = net.trafo["mag0_percent"].fillna(100.0)
        net.trafo["mag0_rx"] = net.trafo["mag0_rx"].fillna(0.0)
        net.trafo["si0_hv_partial"] = net.trafo["si0_hv_partial"].fillna(0.9)
    return net


def _to_asymmetric(net):
    """Dengeli yükleri faz bazlı tabloya taşır (runpp_3ph asymmetric_load ister).

    Bağlantı DELTA seçilir: orta gerilim fiderlerinde yükler dağıtım trafoları
    üzerinden bağlanır ve OG tarafından bakıldığında toprak yolu görünmez.
    Sonuç fiziksel olarak önemlidir: fazlar arası dengesiz yüklenme negatif
    bileşen (V2) üretir ama SIFIR bileşen (V0) üretmez. Böylece V0 temiz bir
    "toprak arızası" göstergesi olarak kalır ve nadir sınıf (faz dengesizliği)
    faz-toprak kısa devresinden ayrışır.

    Taban dağılım eşit üçtür; faz eşitsizliği senaryo üretecinde zaman adımı
    başına uygulanır.
    """
    for _, ld in net.load.iterrows():
        pp.create_asymmetric_load(
            net, bus=int(ld.bus), type="delta",
            p_a_mw=ld.p_mw / 3, p_b_mw=ld.p_mw / 3, p_c_mw=ld.p_mw / 3,
            q_a_mvar=ld.q_mvar / 3, q_b_mvar=ld.q_mvar / 3, q_c_mvar=ld.q_mvar / 3)
    net.load["in_service"] = False
    return net


def _fault_scale(net) -> tuple[np.ndarray, np.ndarray]:
    """IEC 60909 tek-faz kısa devre akımından bara başına arıza güç ölçeği.

    Sonda ölçümü: sabit-güç arıza çekişinin yakınsama sınırı, barada hesaplanan
    ikss ile neredeyse orantılıdır (ör. IEEE 33 bara 16: sınır 0,375 MW ↔
    ikss 0,351 kA; bara 6: 1,66 MW ↔ 1,42 kA). Bu yüzden ikss'i MW ölçeğine
    çevirip arıza şiddetini bara bazında buna oturtuyoruz: aynı "şiddet"
    değeri, güçlü barada büyük, zayıf barada küçük akım demek olur.
    """
    n = len(net.bus)
    try:
        sc_net = net.deepcopy()
        shortcircuit.calc_sc(sc_net, fault="1ph", case="max", ip=False, tk_s=1.0)
        ikss = sc_net.res_bus_sc.ikss_ka.reindex(net.bus.index).values.astype(float)
        ikss = np.nan_to_num(ikss, nan=float(np.nanmedian(ikss)))
    except Exception:
        # kısa devre hesabı kurulamazsa nötr ölçek (bütün baralar eşit)
        ikss = np.ones(n, dtype=float)
    # ikss (kA) → yakınsayan çekiş ölçeği (MW); sonda regresyonundan ~1,15 kat
    scale = np.clip(ikss * 1.15, 0.15, 8.0)
    return scale.astype(np.float32), ikss.astype(np.float32)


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


# IEEE 33-bus yeniden konfigürasyonları (çoklu-topoloji eğitimi).
# Değer: 37 dalın 0-indeksli AÇIK dal kümesi; kalan 32 dal radyal ağacı kurar.
# Açık dallar hat tablosundan tamamen ÇIKARILIR — böylece varyant, graf yapısı
# (edge_index) düzeyinde de farklı bir şebekedir; model tek graf şeklini
# ezberleyemez. Konfigürasyonlar fider yeniden konfigürasyon literatürünün
# bilinen radyal çözümleridir; radyallik + yakınsama load_grid'de doğrulanır.
IEEE33_VARIANTS = {
    # Baran-Wu kayıp minimizasyonu konfigürasyonu: açık dallar {7,9,14,32,37}
    "ieee33_v1": (6, 8, 13, 31, 36),
    # Tek halka takası: 9-15 ring anahtarı kapalı, ana fiderde dal 11 açık
    "ieee33_v2": (32, 10, 34, 35, 36),
}


def _apply_variant(net, name: str):
    """Varyantın açık dallarını tablodan çıkarır ve radyalliği doğrular."""
    open_rows = IEEE33_VARIANTS[name]
    net.line["in_service"] = True
    net.line = net.line.drop(net.line.index[list(open_rows)])
    n_line = int(net.line.in_service.sum())
    if n_line != len(net.bus) - 1:
        raise ValueError(f"{name}: {n_line} hat / {len(net.bus)} bara — radyal değil")
    try:
        pp.runpp(net, numba=False)
    except Exception as e:
        raise ValueError(f"{name}: güç akışı yakınsamadı — {e}") from e
    if net.res_bus.vm_pu.isna().any():
        raise ValueError(f"{name}: beslenemeyen bara var (NaN gerilim)")
    return net


def _synth_feeder(seed: int):
    """Trafolu sentetik radyal fider — yapısal çeşitlilik için (deney 2).

    Gerekçe: Görülmemiş test şebekesi (CIGRE MV) transformatör içerir; IEEE 33
    ve varyantlarında hiç trafo yoktur. Model Dyn sekans davranışını eğitimde
    hiç görmez. Bu üreteç, CIGRE'nin YAPISAL AİLESİNDEN (kökte HV/MV Dyn trafo
    + radyal MV gövde) ama CIGRE'nin kendisi olmayan rastgele fiderler kurar —
    test sızıntısı yok. Parametre aralıkları CIGRE MV / IEEE 33 mertebesinde.
    Aynı seed her çağrıda aynı şebekeyi üretir (önbellek ve çok-süreç tutarlı).
    """
    rng = np.random.default_rng(seed)
    net = pp.create_empty_network(sn_mva=1.0)
    n_mv = int(rng.integers(24, 40))
    b_hv = pp.create_bus(net, vn_kv=110.0, name="hv")
    pp.create_ext_grid(net, bus=b_hv, vm_pu=1.02)
    b_root = pp.create_bus(net, vn_kv=20.0, name="mv0")
    pp.create_transformer(net, hv_bus=b_hv, lv_bus=b_root,
                          std_type="25 MVA 110/20 kV")
    # std tip YNd5 taşır; runpp_3ph yalnız YNyn/Dyn/Yzn destekler. CIGRE
    # ailesiyle ve r2_mask varsayımıyla tutarlı olarak Dyn'e zorlanır.
    net.trafo["vector_group"] = "Dyn"
    buses = [b_root]
    for i in range(1, n_mv):
        # son eklenenlere yakın ebeveyn seçimi: zincir + dallanma karışımı
        lo = max(0, len(buses) - 6)
        parent = buses[int(rng.integers(lo, len(buses)))]
        b = pp.create_bus(net, vn_kv=20.0, name=f"mv{i}")
        pp.create_line_from_parameters(
            net, from_bus=parent, to_bus=b,
            length_km=float(rng.uniform(0.4, 2.5)),
            r_ohm_per_km=float(rng.uniform(0.16, 0.45)),
            x_ohm_per_km=float(rng.uniform(0.10, 0.40)),
            c_nf_per_km=float(rng.uniform(150.0, 300.0)),
            max_i_ka=0.4)
        buses.append(b)
        if rng.random() < 0.75:
            pp.create_load(net, bus=b,
                           p_mw=float(rng.uniform(0.08, 0.5)),
                           q_mvar=float(rng.uniform(0.02, 0.2)))
    pp.runpp(net, numba=False)  # yakınsama garantisi erken doğrulanır
    return net


def load_grid(name: str) -> Grid:
    if name == "ieee33":
        net = pn.case33bw()
    elif name in IEEE33_VARIANTS:
        net = _apply_variant(pn.case33bw(), name)
    elif name.startswith("synth_t"):
        net = _synth_feeder(40 + int(name.rsplit("t", 1)[1]))
    elif name == "cigre_mv":
        net = pn.create_cigre_network_mv(with_der=False)
    else:
        raise ValueError(f"bilinmeyen şebeke: {name}")
    edge_index, edge_attr = _build_graph(net)
    # nominal (pozitif bileşen) Ybus dengeli çözümden çıkarılır; Ybus yüklerden
    # bağımsız olduğu için faz bazlı dönüşümden ÖNCE alınması güvenlidir
    ybus, ppc_index, base_mva = _nominal_ybus(net)

    net = _prepare_3ph(net)
    scale, ikss = _fault_scale(net)
    net = _to_asymmetric(net)

    # negatif bileşen residüeli (r2) trafo baralarında güvenilmez: Y2 ≈ Y1
    # yaklaşımı orada geçersizdir (Dyn vektör grubu sekans kaydırır) ve trafo
    # barası şebekedeki HERHANGİ bir dengesizliğe anten gibi tepki verir —
    # ölçüldü: CIGRE MV sağlıklı durumda trafo baraları residüel 4-6.7,
    # diğerleri ~0.8. Bu baralarda r2 maskelenir, r1 konuşur.
    bus_pos = {b: i for i, b in enumerate(net.bus.index)}
    r2_mask = np.ones(len(net.bus), dtype=np.float32)
    for _, tr in net.trafo.iterrows():
        for b in (int(tr.hv_bus), int(tr.lv_bus)):
            if b in bus_pos:
                r2_mask[bus_pos[b]] = 0.0

    return Grid(name=name, net=net, edge_index=edge_index, edge_attr=edge_attr,
                ybus=ybus, ppc_index=ppc_index, base_mva=base_mva,
                phys_edge_index=_physics_edges(ybus, ppc_index),
                fault_scale=scale, ikss_1ph_ka=ikss, r2_mask=r2_mask)
