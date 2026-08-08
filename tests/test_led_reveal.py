"""LED truth-reveal rendering stays compatible with the existing mock driver."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from hardware.led_server import C_CAND, C_FAULT, LedBackend, LedState


class LedRevealTests(unittest.TestCase):
    def test_reveal_keeps_prediction_red_and_truth_green(self):
        backend = LedBackend(4, brightness=0.3, force_mock=True)
        state = LedState.__new__(LedState)
        state.led = backend
        state.map = {}

        state._draw_reveal({
            "n_nodes": 4,
            "sensor_mask": [1, 1, 0, 1],
            "predicted_node": 1,
            "true_node": 2,
            "top_k": [
                {"node": 1, "probability": 0.6},
                {"node": 0, "probability": 0.25},
                {"node": 3, "probability": 0.1},
            ],
        }, t=0)

        self.assertEqual(backend.pixels[0], C_CAND)
        self.assertEqual(backend.pixels[1], C_FAULT)
        self.assertGreater(backend.pixels[2][1], backend.pixels[2][0])
        self.assertEqual(backend.pixels[3], C_CAND)


if __name__ == "__main__":
    unittest.main()
