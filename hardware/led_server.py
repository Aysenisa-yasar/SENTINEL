"""SENTINEL LED sunucusu — Raspberry Pi üzerinde çalışır.

Görevi tek: laptoptan gelen teşhis sonucunu maketteki LED'lere yansıtmak.
Model burada KOŞMAZ (torch_geometric'i Pi'de derlemek gereksiz zahmet);
çıkarımı laptop yapar, buraya yalnızca JSON sonuç düşer.

Donanım: WS2812B (NeoPixel) adreslenebilir şerit — tek veri pini ile 33 LED
sürülür. Kütüphane yoksa (ör. laptopta prova ederken) otomatik olarak konsola
çizen sahte sürücüye düşer; protokol ve animasyonlar birebir aynı çalışır.

Kullanım:
    python hardware/led_server.py                  # 0.0.0.0:880
    python hardware/led_server.py --port 8080 --brightness 0.4
    python hardware/led_server.py --mock           # donanımı zorla yok say

Uç noktalar:
    GET  /health   → durum, LED sayısı, aktif sürücü
    POST /fault    → teşhis sonucunu göster (bkz. scripts/led_bridge.py)
    POST /scan     → tarama animasyonu (ölçüm toplanıyor)
    POST /reveal   → gerçek düğümü yeşil göster (demo sonuç açılımı)
    POST /clear    → boşta moduna dön
"""
from __future__ import annotations

import argparse
import json
import math
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

HERE = Path(__file__).resolve().parent
DEFAULT_MAP = HERE / "led_map.json"

# renk paleti (R, G, B) — site ile aynı dil: mavi normal, turkuaz sensör,
# kehribar aday, kırmızı arıza
C_OFF = (0, 0, 0)
C_IDLE = (0, 18, 34)
C_SENSOR = (0, 60, 55)
C_SCAN = (30, 140, 210)
C_CAND = (150, 70, 0)
C_FAULT = (200, 12, 8)
C_TRUE = (8, 190, 58)


class LedBackend:
    """WS2812B şeridi ya da konsol taklidi — aynı arayüz."""

    def __init__(self, n: int, brightness: float, force_mock: bool = False):
        self.n = n
        self.pixels = [C_OFF] * n
        self.driver = "mock"
        self._strip = None
        if not force_mock:
            try:
                from rpi_ws281x import PixelStrip  # type: ignore

                self._strip = PixelStrip(
                    n, 18, 800_000, 10, False, int(brightness * 255), 0
                )
                self._strip.begin()
                self.driver = "ws281x"
            except Exception as exc:  # kütüphane yok / yetki yok / Pi değil
                print(f"[led] donanım sürücüsü yok ({exc.__class__.__name__}), "
                      f"sahte moda geçiliyor")

    def set(self, i: int, rgb):
        if 0 <= i < self.n:
            self.pixels[i] = rgb

    def fill(self, rgb):
        self.pixels = [rgb] * self.n

    def show(self):
        if self._strip is not None:
            from rpi_ws281x import Color  # type: ignore

            for i, (r, g, b) in enumerate(self.pixels):
                self._strip.setPixelColor(i, Color(r, g, b))
            self._strip.show()
        else:
            print("[led] " + "".join(self._glyph(p) for p in self.pixels), flush=True)

    @staticmethod
    def _glyph(rgb) -> str:
        """Sahte modda tek karakterle renk ayrımı (kehribar aday ile kırmızı
        arıza karışmamalı: ikisi de kırmızı baskın, yeşil kanalı ayırt eder)."""
        r, g, b = rgb
        if r > 60 and g < 40:
            return "X"          # kırmızı nabız — arıza kaynağı
        if r > 60:
            return "+"          # kehribar — alternatif aday
        if g > 100 and b < 90:
            return "T"          # yeşil — gerçek düğüm (truth reveal)
        if b > 90:
            return "*"          # parlak mavi — tarama
        if g > 40:
            return "o"          # turkuaz — sensörlü
        if b > 0:
            return "."          # sönük mavi — sensörsüz
        return " "


class LedState:
    """Animasyonları tek iş parçacığında yürüten durum makinesi."""

    def __init__(self, backend: LedBackend, node_to_led: dict[int, int]):
        self.led = backend
        self.map = node_to_led
        self.lock = threading.Lock()
        self.mode = "idle"
        self.payload: dict = {}
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()

    def _led_of(self, node: int) -> int:
        return self.map.get(node, node)

    def _active_count(self, payload: dict) -> int:
        """Topolojinin düğüm sayısı; şerit daha uzunsa fazlası söndürülür
        (ör. CIGRE MV 15 bara, şerit 33 LED — kalanlar 'sağlıklı' görünmemeli)."""
        n = int(payload.get("n_nodes") or self.led.n)
        return max(0, min(n, self.led.n))

    def set_mode(self, mode: str, payload: dict | None = None):
        with self.lock:
            self.mode = mode
            self.payload = payload or {}

    def stop(self):
        self._stop.set()
        self._thread.join(timeout=2)

    def _run(self):
        t = 0
        while not self._stop.is_set():
            with self.lock:
                mode, payload = self.mode, dict(self.payload)
            if mode == "idle":
                self._draw_idle(payload, t)
            elif mode == "scan":
                self._draw_scan(payload, t)
            elif mode == "fault":
                self._draw_fault(payload, t)
            elif mode == "reveal":
                self._draw_reveal(payload, t)
            self.led.show()
            t += 1
            time.sleep(0.08)

    def _base_layer(self, payload, n_active: int):
        """Sensörlü/sensörsüz taban katmanı; topoloji dışı LED'ler söner."""
        mask = payload.get("sensor_mask") or []
        self.led.fill(C_OFF)
        for node in range(n_active):
            sensored = mask[node] if node < len(mask) else 1
            self.led.set(self._led_of(node), C_SENSOR if sensored else C_IDLE)

    def _draw_idle(self, payload, t):
        self._base_layer(payload, self._active_count(payload))

    def _draw_scan(self, payload, t):
        n = self._active_count(payload)
        self.led.fill(C_OFF)
        for node in range(n):
            self.led.set(self._led_of(node), C_IDLE)
        for k in range(4):  # kısa kuyruklu koşan nokta
            node = (t - k) % max(n, 1)
            fade = 1.0 - k * 0.25
            self.led.set(self._led_of(node), tuple(int(c * fade) for c in C_SCAN))

    def _draw_fault(self, payload, t):
        probs = payload.get("node_probs") or []
        fault = int(payload.get("fault_node", -1))
        n = self._active_count(payload)
        self._base_layer(payload, n)
        # en olası 3 aday kehribar, kaynak kırmızı nabız
        ranked = sorted(range(len(probs)), key=lambda i: probs[i], reverse=True)[:3]
        for node in ranked:
            if node != fault and node < n:
                self.led.set(self._led_of(node), C_CAND)
        if 0 <= fault < n:
            pulse = 0.45 + 0.55 * (1 + math.cos(t * 0.5)) / 2
            self.led.set(self._led_of(fault), tuple(int(c * pulse) for c in C_FAULT))

    def _draw_reveal(self, payload, t):
        """Show prediction candidates and reveal labelled truth in green."""
        probs = payload.get("node_probs") or []
        top_k = payload.get("top_k") or []
        predicted = int(payload.get("predicted_node", payload.get("fault_node", -1)))
        truth = int(payload.get("true_node", -1))
        n = self._active_count(payload)
        self._base_layer(payload, n)

        if top_k:
            ranked = [int(item.get("node", -1)) for item in top_k[:3]]
        else:
            ranked = sorted(range(len(probs)), key=lambda i: probs[i], reverse=True)[:3]
        for node in ranked:
            if node not in (predicted, truth) and 0 <= node < n:
                self.led.set(self._led_of(node), C_CAND)
        if 0 <= predicted < n and predicted != truth:
            self.led.set(self._led_of(predicted), C_FAULT)
        if 0 <= truth < n:
            pulse = 0.7 + 0.3 * (1 + math.cos(t * 0.35)) / 2
            self.led.set(self._led_of(truth), tuple(int(c * pulse) for c in C_TRUE))


class Handler(BaseHTTPRequestHandler):
    state: LedState = None  # type: ignore
    protocol_version = "HTTP/1.1"

    def log_message(self, fmt, *args):  # varsayılan gürültülü günlüğü kıs
        pass

    def _json(self, code: int, body: dict):
        raw = json.dumps(body, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def do_GET(self):
        if self.path.rstrip("/") in ("/health", ""):
            self._json(200, {
                "status": "ok",
                "leds": self.state.led.n,
                "driver": self.state.led.driver,
                "mode": self.state.mode,
                "protocol_schema": 1,
                "events": ["scan", "prediction", "reveal", "clear"],
            })
        else:
            self._json(404, {"error": "bilinmeyen uç nokta"})

    def do_POST(self):
        length = int(self.headers.get("Content-Length") or 0)
        raw = self.rfile.read(length) if length else b"{}"
        try:
            payload = json.loads(raw or b"{}")
        except json.JSONDecodeError:
            self._json(400, {"error": "geçersiz JSON"})
            return

        path = self.path.rstrip("/")
        if path == "/fault":
            node = payload.get("fault_node")
            if not isinstance(node, int):
                self._json(400, {"error": "fault_node (int) zorunlu"})
                return
            self.state.set_mode("fault", payload)
            print(f"[olay] düğüm {node} · {payload.get('fault_type_tr', '?')} · "
                  f"güven {payload.get('confidence', 0):.3f}", flush=True)
            self._json(200, {"status": "gösteriliyor", "fault_node": node})
        elif path == "/scan":
            self.state.set_mode("scan", payload)
            self._json(200, {"status": "tarama"})
        elif path == "/reveal":
            node = payload.get("true_node")
            if not isinstance(node, int):
                self._json(400, {"error": "true_node (int) zorunlu"})
                return
            self.state.set_mode("reveal", payload)
            print(f"[olay] gerçek düğüm {node} · "
                  f"{'İSABET' if payload.get('correct') else 'ISKA'}", flush=True)
            self._json(200, {"status": "gerçek gösteriliyor", "true_node": node})
        elif path == "/clear":
            self.state.set_mode("idle", payload)
            self._json(200, {"status": "boşta"})
        else:
            self._json(404, {"error": "bilinmeyen uç nokta"})


def load_map(path: Path, n: int) -> dict[int, int]:
    """Düğüm (0-tabanlı yerel indeks) → LED sırası eşlemesi."""
    if path.exists():
        raw = json.loads(path.read_text(encoding="utf-8"))
        return {int(k): int(v) for k, v in raw.get("node_to_led", {}).items()}
    return {i: i for i in range(n)}


def main():
    ap = argparse.ArgumentParser(description="SENTINEL LED sunucusu (Raspberry Pi)")
    ap.add_argument("--host", default="0.0.0.0")
    ap.add_argument("--port", type=int, default=8080)
    ap.add_argument("--leds", type=int, default=33, help="şeritteki LED sayısı")
    ap.add_argument("--brightness", type=float, default=0.35)
    ap.add_argument("--map", type=Path, default=DEFAULT_MAP)
    ap.add_argument("--mock", action="store_true", help="donanımı yok say, konsola çiz")
    args = ap.parse_args()

    backend = LedBackend(args.leds, args.brightness, force_mock=args.mock)
    state = LedState(backend, load_map(args.map, args.leds))
    Handler.state = state

    srv = ThreadingHTTPServer((args.host, args.port), Handler)
    print(f"[led] sunucu hazır: http://{args.host}:{args.port}  "
          f"({args.leds} LED, sürücü: {backend.driver})", flush=True)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        state.stop()
        backend.fill(C_OFF)
        backend.show()
        srv.server_close()
        print("[led] kapatıldı")


if __name__ == "__main__":
    main()
