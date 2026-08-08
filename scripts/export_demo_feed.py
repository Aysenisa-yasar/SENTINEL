"""Sahne demosu akışını (live_feed.jsonl) GERÇEK model tahminlerinden üretir.

web/public/demo/live_feed.jsonl, React sitesindeki "canlı teşhis" panelini
besler. Panel bir CANLI BAĞLANTI değil, kaydedilmiş gerçek çıktıların
oynatıcısıdır: sahada aynı olaylar Raspberry Pi'den (scripts/led_bridge.py)
aynı protokolle akar — bu yüzden dosya, Pi olmadan da demoyu bire bir gösterir.

Her senaryo için olay dizisi:
    scan → prediction (kör: gerçek düğüm gizli) → wait → reveal → clear

Kaynak: site/site_data.js (eğitilmiş TopoFault'un gerçek çıktıları)
Çıktı : web/public/demo/live_feed.jsonl

Kullanım: python scripts/export_demo_feed.py
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from sentinel.config import ROOT
from sentinel.demo_protocol import (clear_event, prediction_event, reveal_event,
                                    scan_event, wait_event)

CLASS_TR = ["Sağlıklı", "Kısa devre", "Hat kopması", "Aşırı yük", "Faz dengesizliği"]
CLASS_EN = ["healthy", "short_circuit", "line_outage", "overload", "phase_imbalance"]


def uncertainty(probs, pred):
    """Top-1 ile top-2 arasındaki mesafeden türetilen basit belirsizlik ölçüsü."""
    ordered = sorted(probs, reverse=True)
    if len(ordered) < 2:
        return 0.0
    return round(max(0.0, 1.0 - (ordered[0] - ordered[1])) * 0.35, 3)


def main():
    raw = (ROOT / "site" / "site_data.js").read_text(encoding="utf-8")
    D = json.loads(raw.split("=", 1)[1].strip().rstrip(";"))

    events = []
    seq = 0
    for topo_key in ("ieee33", "cigre_mv"):
        topo = D["topologies"][topo_key]
        n = topo["n"]
        for sc in D["scenarios"][topo_key]:
            if sc["class"] == 0:
                continue
            mask = [int(v) for v in sc["mask"]]
            probs = [float(v) for v in sc["locProbs"]]
            payload = {
                "topology": topo_key,
                "n_nodes": n,
                "sensor_mask": mask,
                "node_probs": probs,
                "fault_node": int(sc["predBus"]),
                "true_node": int(sc["trueBus"]),
                "confidence": float(sc["conf"]),
                "uncertainty": uncertainty(probs, sc["predBus"]),
                "fault_type": CLASS_EN[sc["class"]],
                "fault_type_tr": CLASS_TR[sc["class"]],
                "severity": round(float(sc["severity"]), 3),
                "coverage": round(float(sc["coverage"]), 2),
                "scenario_id": f"{topo_key}-{CLASS_EN[sc['class']]}-{sc['trueBus']}",
            }
            # Zamanlama izlenebilirlik için ayarlandı: oynatıcı "prediction" ve
            # "reveal" olaylarından sonra yalnızca 80 ms bekler, dolayısıyla
            # ekranda kalma süresini araya konan wait olayları belirler.
            # Tarama süresi düğüm sayısıyla ölçeklenir (düğüm başına ~80 ms),
            # oynatıcı bunu 2,8 sn ile sınırlar.
            scan_s = min(2.8, max(1.6, n * 0.08))
            for ev in (scan_event(topo_key, n, mask, duration=scan_s),
                       prediction_event(payload),
                       wait_event(2.6),      # top-3 aday okunsun
                       reveal_event(payload),
                       wait_event(4.0),      # gerçek düğüm ve sonuç okunsun
                       clear_event(topo_key, n, mask),
                       wait_event(0.8)):     # senaryolar arası nefes
                seq += 1
                ev["seq"] = seq
                ev["generated"] = D["generated"]
                events.append(ev)

    out = ROOT / "web" / "public" / "demo" / "live_feed.jsonl"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(json.dumps(e, ensure_ascii=False) for e in events) + "\n",
                   encoding="utf-8")

    reveals = [e for e in events if e["event"] == "reveal"]
    hit = sum(1 for e in reveals if e["correct"])
    print(f"live_feed.jsonl yazildi: {len(events)} olay, {len(reveals)} senaryo")
    print(f"  tam isabet: {hit}/{len(reveals)}")
    for e in reveals:
        print(f"  {e['topology']:9s} {e['fault_type_tr']:18s} "
              f"gercek {e['true_node']:2d} -> tahmin {e['predicted_node']:2d} "
              f"(guven %{e['confidence']*100:.1f}) "
              f"{'TAM ISABET' if e['correct'] else 'komsu'}")


if __name__ == "__main__":
    main()
