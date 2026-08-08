"""Fast tests for the shared Python/Pi/MATLAB demo protocol."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from sentinel.demo_protocol import (append_jsonl, prediction_event,
                                    clear_event, reset_jsonl, reveal_event,
                                    scan_event, top_k_candidates, wait_event)


def sample_payload():
    return {
        "schema": 1,
        "topology": "ieee33",
        "n_nodes": 4,
        "fault_node": 2,
        "bus": 3,
        "fault_type": "short_circuit",
        "fault_type_tr": "Kısa devre",
        "confidence": 0.6,
        "uncertainty": 0.08,
        "severity": 1.2,
        "node_probs": [0.1, 0.2, 0.6, 0.1],
        "sensor_mask": [1, 1, 0, 1],
        "true_node": 3,
    }


class DemoProtocolTests(unittest.TestCase):
    def test_top_k_is_stable_and_descending(self):
        self.assertEqual(top_k_candidates([0.2, 0.5, 0.2, 0.1], 3), [
            {"node": 1, "probability": 0.5},
            {"node": 0, "probability": 0.2},
            {"node": 2, "probability": 0.2},
        ])

    def test_prediction_is_blind_and_pi_compatible(self):
        event = prediction_event(sample_payload())
        self.assertEqual(event["event"], "prediction")
        self.assertEqual(event["fault_node"], 2)
        self.assertEqual(event["predicted_node"], 2)
        self.assertNotIn("true_node", event)
        self.assertEqual([item["node"] for item in event["top_k"]], [2, 1, 0])

    def test_reveal_contains_truth_after_prediction(self):
        event = reveal_event(sample_payload())
        self.assertEqual(event["event"], "reveal")
        self.assertEqual(event["predicted_node"], 2)
        self.assertEqual(event["true_node"], 3)
        self.assertFalse(event["correct"])

    def test_jsonl_feed_contains_one_event_per_line(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            feed = Path(temp_dir) / "live_feed.jsonl"
            append_jsonl(feed, scan_event("ieee33", 4, [1, 1, 0, 1]), reset=True)
            append_jsonl(feed, prediction_event(sample_payload()))
            rows = [
                json.loads(line)
                for line in feed.read_text(encoding="utf-8").splitlines()
            ]
        self.assertEqual([row["event"] for row in rows], ["scan", "prediction"])

    def test_recorded_lifecycle_preserves_demo_timing(self):
        payload = sample_payload()
        events = [
            scan_event("ieee33", 4, payload["sensor_mask"]),
            prediction_event(payload),
            wait_event(2.0),
            reveal_event(payload),
            wait_event(2.5),
            clear_event("ieee33", 4, payload["sensor_mask"]),
        ]
        self.assertEqual(
            [event["event"] for event in events],
            ["scan", "prediction", "wait", "reveal", "wait", "clear"],
        )
        self.assertNotIn("true_node", events[1])
        self.assertEqual(events[3]["true_node"], 3)

    def test_reset_jsonl_removes_stale_events(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            feed = Path(temp_dir) / "live_feed.jsonl"
            append_jsonl(feed, scan_event("ieee33", 1, [1]))
            reset_jsonl(feed)
            self.assertEqual(feed.read_text(encoding="utf-8"), "")

    def test_invalid_vector_lengths_are_rejected(self):
        payload = sample_payload()
        payload["node_probs"] = [0.5, 0.5]
        with self.assertRaises(ValueError):
            prediction_event(payload)
        with self.assertRaises(ValueError):
            scan_event("ieee33", 4, [1, 1, 1])


if __name__ == "__main__":
    unittest.main()
