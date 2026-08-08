# SENTINEL MATLAB demo istemcisi

Bu klasör, Python/TopoFault tahminlerini MATLAB üzerinde gösteren isteğe bağlı
demo katmanıdır. MATLAB model çalıştırmaz ve ayrı bir topoloji gerçeği tutmaz;
IEEE 33-bus ve CIGRE MV grafikleri Python'daki `load_grid()` fonksiyonundan
üretilen `topologies.json` dosyasından okunur.

## Hazırlık

Proje kökünde:

```bash
python scripts/export_demo_topologies.py
```

MATLAB klasörünü çalışma dizini yapın veya MATLAB path'ine ekleyin.

Hazır senaryoyu oynatmak için:

```matlab
sentinel_led_demo('scenario_example.jsonl', 'file')
```

Canlı TopoFault akışını izlemek için önce MATLAB'da:

```matlab
sentinel_led_demo('live_feed.jsonl', 'live')
```

Ardından proje kökünde:

```bash
python scripts/led_bridge.py --dry-run --matlab-feed matlab/live_feed.jsonl --reset-matlab-feed
```

Raspberry Pi bağlıysa `--dry-run` kaldırılır. Aynı tahmin Pi LED şeridine ve
MATLAB ekranına gider.

## Görsel sözleşme

- Turkuaz: ölçülen/sensörlü düğüm
- Sönük mavi: sensörsüz düğüm
- Kırmızı: modelin birinci tahmini
- Kehribar: ikinci ve üçüncü aday
- Yeşil halka: `reveal` olayından sonra gerçek düğüm

Tahmin olayı gerçek düğümü taşımaz. Gerçek konum ayrı `reveal` olayıyla açılır;
bu sayede demo sırasında sonuç önceden sızmaz.

Gereksinim: MATLAB R2019b veya daha yeni sürüm. Ek toolbox gerekmez.
