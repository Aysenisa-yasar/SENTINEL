# SENTINEL — Fiziksel LED Demosu

Teşhis sonucunu maketteki LED'lere yansıtan donanım katmanı.

## Mimari

```
Laptop                                   Raspberry Pi
┌──────────────────────────┐  HTTP/JSON  ┌────────────────────┐   veri pini
│ scripts/led_bridge.py    │ ──────────► │ hardware/          │ ─────────────► WS2812B
│  · pandapower senaryosu  │  POST /scan │   led_server.py    │      (GPIO18)   33 LED
│  · TopoFault çıkarımı    │  POST /fault│  · LED sürücü      │
│  · MC-dropout belirsizlik│             │  · animasyonlar    │
└──────────────────────────┘             └────────────────────┘
```

Model **Pi'de koşmaz**. `torch_geometric`'i Raspberry Pi'de derlemek saatler
alır ve çoğu zaman başarısız olur; ayrıca demo akışında Pi'nin görevi zaten
yalnızca "ilgili düğümün LED'ini yakmak". Çıkarım laptopta, Pi ince istemci.

## Donanım

33 düğüm var, Pi'de ~26 kullanılabilir GPIO pini — **düğüm başına bir pin
çıkmaz**. Çözüm adreslenebilir şerit:

| Parça | Not |
|---|---|
| WS2812B / NeoPixel şerit, ≥33 LED | Tek veri pini, LED başına bağımsız RGB |
| 5 V güç kaynağı, ≥3 A | LED'ler **Pi'nin 5V pininden beslenmez** |
| 330–470 Ω direnç | Veri hattına seri (ilk LED'i korur) |
| 1000 µF kondansatör | Besleme uçlarına paralel (akım sıçraması) |
| Seviye çevirici (74AHCT125) | Pi 3,3 V veri → 5 V şerit; kısa hatta çoğu zaman şart değil |

Kablolama: şerit `GND` → Pi `GND` (ortak toprak **zorunlu**), şerit `DIN` →
direnç → Pi `GPIO18` (pin 12), şerit `5V` → harici besleme `+5V`.

Alternatif: 74HC595 kaydırmalı yazmaç zinciri (tek renk, daha çok kablo).

## Kurulum (Raspberry Pi)

```bash
sudo pip3 install rpi-ws281x
```

Sunucuyu başlatın — WS2812B zamanlaması DMA eriştiği için `sudo` gerekir:

```bash
sudo python3 hardware/led_server.py --leds 33 --brightness 0.35
```

Kütüphane veya donanım yoksa sunucu otomatik olarak **sahte moda** düşer ve
LED durumunu konsola çizer; protokol aynı kalır, yani donanım gelmeden de
uçtan uca prova yapılabilir.

## Çalıştırma

Pi'de sunucu ayakta iken, laptopta:

```bash
python scripts/led_bridge.py --host 192.168.1.42:8080 --loop 3
```

Donanımsız prova (her ikisi de laptopta):

```bash
python hardware/led_server.py --mock --port 8080
```

```bash
python scripts/led_bridge.py --host 127.0.0.1:8080 --loop 3
```

Yalnızca teşhisi görmek, ağa hiç çıkmamak için: `--dry-run`.

## Uç noktalar

| Yöntem | Yol | Gövde | Etki |
|---|---|---|---|
| GET | `/health` | — | Durum, LED sayısı, aktif sürücü |
| POST | `/scan` | `{}` | Tarama animasyonu (ölçüm toplanıyor) |
| POST | `/fault` | teşhis JSON'u | Kaynağı kırmızı yakar, ilk 3 adayı kehribar |
| POST | `/reveal` | `true_node` içeren demo olayı | Gerçek düğümü yeşil gösterir |
| POST | `/clear` | `{}` | Boşta moduna döner |

`/fault` gövdesinin şeması `scripts/led_bridge.py` başlığında belgelidir.
Kritik alan `fault_node`: **0-tabanlı yerel düğüm indeksi** — LED eşlemesi
bunu kullanır (`bus` alanı yalnızca insan okuması içindir).

## Renk dili

| Renk | Anlam |
|---|---|
| Sönük mavi | Sensörsüz düğüm |
| Turkuaz | Sensörlü düğüm (normal) |
| Koşan mavi | Ölçüm taraması |
| Kehribar | Alternatif aday (ilk 3) |
| Kırmızı nabız | Tahmin edilen arıza kaynağı |
| Yeşil nabız | Sonuç açılımında gerçek düğüm |

## LED eşlemesi

`led_map.json` içindeki `node_to_led` tablosu, mantıksal düğüm indeksini
şerit üzerindeki fiziksel LED sırasına çevirir. Maket kablolandıktan sonra
şeridin geçtiği yol düğüm numaralarıyla aynı sırada olmayacaktır — tabloyu
o zaman düzenleyin, kodu değiştirmeye gerek yok.

## MATLAB ile eşzamanlı gösterim

`scripts/led_bridge.py --matlab-feed matlab/live_feed.jsonl` kullanıldığında
aynı TopoFault tahmini hem bu HTTP sunucusuna hem MATLAB JSONL istemcisine
gönderilir. `prediction` olayı gerçek düğümü taşımaz. Güncellenmiş LED sunucusu
`/reveal` yeteneğini `/health` yanıtında ilan eder; eski sunucularda köprü bu
adımı otomatik olarak atlar ve geriye uyumlu `/fault` akışı devam eder.
