"""Export SENTINEL pandapower topologies for MATLAB and other demo clients."""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from sentinel.config import ROOT
from sentinel.demo_protocol import write_topology_catalog
from sentinel.sim.networks import load_grid


LABELS = {
    "ieee33": "IEEE 33-bus · eğitim topolojisi",
    "cigre_mv": "CIGRE MV · görülmemiş topoloji",
}


def main():
    parser = argparse.ArgumentParser(
        description="MATLAB demo istemcisi için ortak topoloji kataloğu üretir."
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=ROOT / "matlab" / "topologies.json",
        help="çıktı JSON dosyası",
    )
    args = parser.parse_args()

    grids = [load_grid("ieee33"), load_grid("cigre_mv")]
    path = write_topology_catalog(args.output, grids, LABELS)
    print(f"Topoloji kataloğu yazıldı: {path}")


if __name__ == "__main__":
    main()
