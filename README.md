# QUICKEWISE
Intelligent Earthquake Damage Assessment and Response System

## Senaryo veri seti

Python 3.9+ yeterlidir, ek paket gerekmez.

```bash
python src/scenario/generate_scenario.py   # data/scenario/ dosyalarını üretir (seed=42)
python src/scenario/validate_scenario.py   # tutarlılık kontrolü
```

- Veri yapısı: [docs/DATA_CONTRACT.md](docs/DATA_CONTRACT.md)
- Ekip çalışma kuralları: [CONTRIBUTING.md](CONTRIBUTING.md)
