"""Şebeke durum raporu üretir ve admine e-posta gönderir.

"Rapor istenildiğinde" tetiklenen uçtur: operatör panelden ister, bir zamanlayıcı
çağırır ya da arıza bulununca otomatik çalışır. Teşhis eğitilmiş TopoFault
modeliyle burada koşar; rapor hem HTML hem düz metin olarak gider.

Kullanım:
    # kuru çalışma — hiçbir e-posta gitmez, rapor dosyaya yazılır
    python scripts/send_status_report.py --dry-run

    # gerçek gönderim (.env içindeki SMTP ayarlarıyla)
    python scripts/send_status_report.py --to admin@firma.com

    # yalnızca arıza varsa gönder (sessiz izleme için)
    python scripts/send_status_report.py --only-on-fault

    # görülmemiş topolojide, belirli senaryo
    python scripts/send_status_report.py --topology cigre_mv --index 2 --dry-run

Ortam değişkenleri için .env.example dosyasına bakın.
"""
import argparse
import json
import sys
from pathlib import Path

import torch

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from sentinel.config import DATA_DIR, OUT_DIR, ModelConfig
from sentinel.demo_protocol import display_node_label
from sentinel.data.dataset import build_dataset
from sentinel.notify import MailError, build_status_report, send_mail
from sentinel.sim.networks import load_grid
from sentinel.sim.scenarios import silence_solver_noise
from sentinel.topofault.model import TopoFault
from sentinel.topofault.train import predict_with_uncertainty

sys.path.insert(0, str(Path(__file__).resolve().parent))
from led_bridge import diagnose  # teşhis mantığı tek yerde kalsın

GRID_LABEL = {"ieee33": "IEEE 33-bus · ana fider",
              "cigre_mv": "CIGRE MV · görülmemiş topoloji"}


def load_model() -> TopoFault:
    path = OUT_DIR / "models" / "topofault_full.pt"
    if not path.exists():
        raise SystemExit(f"Model bulunamadı: {path}\n"
                         "Önce 'python scripts/run_pipeline.py' ile eğitin.")
    model = TopoFault(ModelConfig())
    model.load_state_dict(torch.load(path, weights_only=True))
    model.eval()
    return model


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--topology", default="ieee33", choices=("ieee33", "cigre_mv"))
    ap.add_argument("--index", type=int, default=0,
                    help="senaryo sırası (varsayılan: ilk arızalı senaryo)")
    ap.add_argument("--to", default="", help="alıcı(lar), virgülle ayrılır")
    ap.add_argument("--requested-by", default="operatör paneli",
                    help="raporu kim istedi (rapora yazılır)")
    ap.add_argument("--only-on-fault", action="store_true",
                    help="arıza yoksa e-posta gönderme")
    ap.add_argument("--dry-run", action="store_true",
                    help="e-posta gönderme; raporu outputs/ altına yaz")
    ap.add_argument("--attach-json", action="store_true",
                    help="makine-okur özeti .json olarak ekle")
    args = ap.parse_args()

    silence_solver_noise()

    cache = DATA_DIR / "processed.pt"
    if not cache.exists():
        raise SystemExit(f"Senaryo önbelleği yok: {cache}\n"
                         "Önce 'python scripts/run_pipeline.py' çalıştırın.")
    scen = torch.load(cache, weights_only=False)["scen"]
    split = "unseen" if args.topology == "cigre_mv" else "test"
    grid = load_grid(args.topology)

    pool = [s for s in scen[split] if s.y_type > 0] or scen[split]
    if not pool:
        raise SystemExit(f"{split} bölmesinde senaryo yok.")
    sc = pool[min(args.index, len(pool) - 1)]

    samples, _ = build_dataset([sc], grid)
    model = load_model()
    diag = diagnose(model, samples[0], grid, args.topology)

    labels = [display_node_label(grid, i) for i in range(len(grid.net.bus))]
    report = build_status_report(diag, GRID_LABEL[args.topology],
                                 requested_by=args.requested_by,
                                 node_labels=labels)

    if args.only_on_fault and report.status == "ok":
        print("Arıza yok — --only-on-fault verildiği için e-posta gönderilmedi.")
        return

    attachments = []
    if args.attach_json:
        blob = json.dumps(report.payload, ensure_ascii=False, indent=2).encode()
        attachments.append(("sentinel_durum.json", blob, "json"))

    recipients = [a.strip() for a in args.to.split(",") if a.strip()] or None

    if args.dry_run:
        OUT_DIR.mkdir(exist_ok=True)
        (OUT_DIR / "status_report_preview.html").write_text(
            report.html, encoding="utf-8")
        (OUT_DIR / "status_report_preview.txt").write_text(
            report.text, encoding="utf-8")
        print("KURU ÇALIŞMA — e-posta gönderilmedi.")
        print(f"Konu: {report.subject}")
        print(f"Durum: {report.status.upper()}")
        print("-" * 60)
        print(report.text)
        print("-" * 60)
        print(f"Önizleme: {OUT_DIR / 'status_report_preview.html'}")
        return

    try:
        res = send_mail(report.subject, report.text, report.html,
                        recipients=recipients, attachments=attachments)
    except MailError as e:
        raise SystemExit(f"E-posta gönderilemedi.\n{e}")
    print(f"Gönderildi → {', '.join(res['recipients'])}")
    print(f"Konu: {res['subject']}")


if __name__ == "__main__":
    main()
