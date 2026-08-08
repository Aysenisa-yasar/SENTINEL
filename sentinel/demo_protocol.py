"""Shared demo protocol for web, Raspberry Pi and MATLAB consumers.

The inference pipeline remains the single source of truth.  Consumers receive
small JSON events and a topology catalogue generated from pandapower grids.
All node identifiers in the protocol are zero-based *local* node indices.
"""
from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Iterable, Mapping, Sequence


SCHEMA_VERSION = 1
PROTOCOL = "sentinel.demo"
TOPOLOGY_PROTOCOL = "sentinel.topology"
EVENTS = {"clear", "scan", "prediction", "reveal", "wait"}


def _json_scalar(value):
    """Convert numpy/pandas scalars to ordinary JSON-compatible values."""
    if hasattr(value, "item"):
        value = value.item()
    if isinstance(value, float) and not math.isfinite(value):
        return None
    return value


def top_k_candidates(probabilities: Sequence[float], k: int = 3) -> list[dict]:
    """Return the highest-probability local nodes in deterministic order."""
    if k < 1:
        raise ValueError("k must be at least 1")
    values = [float(p) for p in probabilities]
    if any(not math.isfinite(p) or p < 0 for p in values):
        raise ValueError("probabilities must be finite and non-negative")
    ranked = sorted(
        enumerate(values),
        key=lambda item: (-item[1], item[0]),
    )[:k]
    return [
        {"node": int(node), "probability": round(probability, 6)}
        for node, probability in ranked
    ]


def topology_entry(grid, label: str | None = None) -> dict:
    """Build a portable topology description from a ``sentinel.sim.Grid``."""
    bus_ids = list(grid.net.bus.index)
    source_buses = set(int(v) for v in grid.net.ext_grid.bus.values)
    names = grid.net.bus["name"] if "name" in grid.net.bus.columns else None

    nodes = []
    for local_index, bus_id in enumerate(bus_ids):
        name_text = display_node_label(grid, local_index)
        nodes.append({
            "index": local_index,
            "bus": _json_scalar(bus_id),
            "label": name_text,
            "kind": "source" if int(bus_id) in source_buses else "bus",
        })

    def unique_edges(edge_index) -> list[list[int]]:
        edges = set()
        for source, target in edge_index.T.tolist():
            source, target = int(source), int(target)
            if source != target:
                edges.add((min(source, target), max(source, target)))
        return [list(edge) for edge in sorted(edges)]

    model_edges = unique_edges(grid.edge_index)
    physical_index = getattr(grid, "phys_edge_index", None)
    physical_edges = unique_edges(physical_index) if physical_index is not None else model_edges

    return {
        "id": grid.name,
        "label": label or grid.name,
        "n_nodes": int(grid.n_nodes),
        "nodes": nodes,
        # MATLAB draws electrically active edges.  model_edges is retained so
        # the catalogue also documents the graph seen by the GNN.
        "edges": physical_edges,
        "electrical_edges": physical_edges,
        "model_edges": model_edges,
    }


def build_topology_catalog(grids: Iterable, labels: Mapping[str, str] | None = None) -> dict:
    """Create the catalogue consumed by the MATLAB renderer."""
    labels = labels or {}
    entries = {
        grid.name: topology_entry(grid, labels.get(grid.name))
        for grid in grids
    }
    return {
        "protocol": TOPOLOGY_PROTOCOL,
        "schema": SCHEMA_VERSION,
        "topologies": entries,
    }


def display_node_label(grid, local_index: int) -> str:
    """Return a human label while preserving zero-based protocol identifiers."""
    bus_ids = list(grid.net.bus.index)
    bus_id = bus_ids[local_index]
    # IEEE 33 literature and the existing web UI use bus labels 1..33, while
    # pandapower stores raw bus keys 0..32.
    if grid.name == "ieee33":
        return str(local_index + 1)
    names = grid.net.bus["name"] if "name" in grid.net.bus.columns else None
    raw_name = names.loc[bus_id] if names is not None else None
    raw_name = _json_scalar(raw_name)
    name_text = "" if raw_name is None else str(raw_name).strip()
    return name_text if name_text and name_text.lower() != "nan" else f"Bara {bus_id}"


def write_topology_catalog(path: Path | str, grids: Iterable,
                           labels: Mapping[str, str] | None = None) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    catalogue = build_topology_catalog(grids, labels)
    path.write_text(
        json.dumps(catalogue, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    return path


def scan_event(topology: str, n_nodes: int, sensor_mask: Sequence[int],
               duration: float = 1.2) -> dict:
    if len(sensor_mask) != int(n_nodes):
        raise ValueError("sensor_mask length must equal n_nodes")
    return {
        "protocol": PROTOCOL,
        "schema": SCHEMA_VERSION,
        "event": "scan",
        "topology": topology,
        "n_nodes": int(n_nodes),
        "sensor_mask": [int(v) for v in sensor_mask],
        "duration": max(0.0, float(duration)),
    }


def prediction_event(payload: Mapping, k: int = 3) -> dict:
    """Create a blind prediction event; ground truth is intentionally omitted."""
    probabilities = [float(v) for v in payload.get("node_probs", [])]
    predicted = int(payload.get("fault_node", payload.get("predicted_node", -1)))
    n_nodes = int(payload["n_nodes"])
    if not 0 <= predicted < n_nodes:
        raise ValueError("predicted node is outside topology")
    if probabilities and len(probabilities) != n_nodes:
        raise ValueError("node_probs length must equal n_nodes")
    sensor_mask = payload.get("sensor_mask", [])
    if sensor_mask and len(sensor_mask) != n_nodes:
        raise ValueError("sensor_mask length must equal n_nodes")
    event = {
        key: value
        for key, value in payload.items()
        if key not in {"true_node", "event", "top_k", "predicted_node"}
    }
    event.update({
        "protocol": PROTOCOL,
        "schema": SCHEMA_VERSION,
        "event": "prediction",
        "predicted_node": predicted,
        "fault_node": predicted,  # Raspberry Pi protocol compatibility
        "top_k": top_k_candidates(probabilities, k) if probabilities else [
            {"node": predicted, "probability": float(payload.get("confidence", 0.0))}
        ],
    })
    return event


def reveal_event(payload: Mapping, k: int = 3) -> dict:
    """Reveal the labelled node after the prediction has been displayed."""
    predicted = int(payload.get("fault_node", payload.get("predicted_node", -1)))
    truth = int(payload["true_node"])
    n_nodes = int(payload["n_nodes"])
    if not 0 <= predicted < n_nodes or not 0 <= truth < n_nodes:
        raise ValueError("prediction or truth is outside topology")
    probabilities = [float(v) for v in payload.get("node_probs", [])]
    return {
        "protocol": PROTOCOL,
        "schema": SCHEMA_VERSION,
        "event": "reveal",
        "topology": str(payload["topology"]),
        "n_nodes": int(payload["n_nodes"]),
        "predicted_node": predicted,
        "true_node": truth,
        "correct": predicted == truth,
        "confidence": float(payload.get("confidence", 0.0)),
        "uncertainty": float(payload.get("uncertainty", 0.0)),
        "fault_type_tr": str(payload.get("fault_type_tr", "")),
        "sensor_mask": [int(v) for v in payload.get("sensor_mask", [])],
        "top_k": top_k_candidates(probabilities, k) if probabilities else [
            {"node": predicted, "probability": float(payload.get("confidence", 0.0))}
        ],
    }


def clear_event(topology: str, n_nodes: int,
                sensor_mask: Sequence[int] = ()) -> dict:
    if sensor_mask and len(sensor_mask) != int(n_nodes):
        raise ValueError("sensor_mask length must equal n_nodes")
    return {
        "protocol": PROTOCOL,
        "schema": SCHEMA_VERSION,
        "event": "clear",
        "topology": topology,
        "n_nodes": int(n_nodes),
        "sensor_mask": [int(v) for v in sensor_mask],
    }


def wait_event(seconds: float) -> dict:
    return {
        "protocol": PROTOCOL,
        "schema": SCHEMA_VERSION,
        "event": "wait",
        "seconds": max(0.0, float(seconds)),
    }


def append_jsonl(path: Path | str, event: Mapping, reset: bool = False) -> Path:
    """Append exactly one UTF-8 JSON event line for live consumers."""
    event_type = str(event.get("event", ""))
    if event_type not in EVENTS:
        raise ValueError(f"unknown demo event: {event_type!r}")
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    mode = "w" if reset else "a"
    with path.open(mode, encoding="utf-8", newline="\n") as handle:
        handle.write(json.dumps(dict(event), ensure_ascii=False, separators=(",", ":")))
        handle.write("\n")
        handle.flush()
    return path


def reset_jsonl(path: Path | str) -> Path:
    """Clear a feed before expensive model/data startup work begins."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("", encoding="utf-8")
    return path
