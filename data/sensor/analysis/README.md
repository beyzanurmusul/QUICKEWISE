# Synthetic sensor scenario verification

Run from the repository root:

```bash
python -m pip install matplotlib
python src/sensor/evaluate_sensor.py
```

Evaluation uses the existing synthetic dataset and post-event labels on the merged main commit fd8a01c. There are 30 buildings, 20 with sensors, 10 without sensors, and 60,000 measurements. All 20 instrumented building scenarios matched their expected status (8 normal, 6 anomaly, 3 missing, 3 invalid). The ten sensorless buildings are UNKNOWN, giving 30/30 scenario agreement overall. UNKNOWN includes missing data and absence of a sensor. This is a consistency check on the same synthetic scenario, not an independent generalization test or an assessment of real structural safety.

The signal plot compares B001 (normal) and B004 (anomaly), using the first reference and post-event windows. The color matrix compares the expected scenario status with the detector output. The CSV contains each building's result.
