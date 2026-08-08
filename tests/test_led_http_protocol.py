"""HTTP compatibility tests for legacy Pi messages and canonical reveal."""
import json
import sys
import threading
import unittest
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from hardware.led_server import Handler, LedBackend, LedState


class LedHttpProtocolTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        backend = LedBackend(4, brightness=0.3, force_mock=True)
        backend.show = lambda: None
        cls.state = LedState(backend, {i: i for i in range(4)})
        Handler.state = cls.state
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.base_url = f"http://127.0.0.1:{cls.server.server_port}"

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.state.stop()
        cls.thread.join(timeout=2)

    def post(self, path, payload):
        request = urllib.request.Request(
            self.base_url + path,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(request, timeout=2) as response:
            return response.status, json.loads(response.read())

    def test_legacy_fault_and_new_reveal_are_both_supported(self):
        status, body = self.post("/fault", {
            "fault_node": 1,
            "n_nodes": 4,
            "node_probs": [0.1, 0.7, 0.15, 0.05],
            "sensor_mask": [1, 1, 0, 1],
        })
        self.assertEqual(status, 200)
        self.assertEqual(body["fault_node"], 1)
        self.assertEqual(self.state.mode, "fault")

        status, body = self.post("/reveal", {
            "event": "reveal",
            "predicted_node": 1,
            "true_node": 2,
            "correct": False,
            "n_nodes": 4,
            "sensor_mask": [1, 1, 0, 1],
        })
        self.assertEqual(status, 200)
        self.assertEqual(body["true_node"], 2)
        self.assertEqual(self.state.mode, "reveal")

        status, _ = self.post("/clear", {"n_nodes": 4})
        self.assertEqual(status, 200)
        self.assertEqual(self.state.mode, "idle")

    def test_health_advertises_reveal_capability(self):
        with urllib.request.urlopen(self.base_url + "/health", timeout=2) as response:
            body = json.loads(response.read())
        self.assertIn("reveal", body["events"])
        self.assertEqual(body["protocol_schema"], 1)


if __name__ == "__main__":
    unittest.main()
