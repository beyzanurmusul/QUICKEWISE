"""QUAKEWISE synthetic sensor analysis and inspection prioritization."""
import argparse
import csv
import math
import statistics
from collections import defaultdict
from pathlib import Path

SAMPLES = 500
EXPECTED_TIMES = frozenset(round(i / 50, 2) for i in range(SAMPLES))
MAX_MISSING_FRACTION = 0.10
Z_THRESHOLD = 3.0
EPSILON = 0.01  # m/s²; limits sensitivity to tiny baseline variation
FIELDS = ("building_id", "sensor_status", "predicted_damage", "priority", "review_status")


def read_csv(path):
    with Path(path).open(encoding="utf-8-sig", newline="") as file:
        return list(csv.DictReader(file))


def window_features(rows):
    if not rows:
        return "UNKNOWN", None
    times = set()
    magnitudes = []
    for row in rows:
        try:
            t = float(row["time_s"])
            if not math.isfinite(t) or t not in EXPECTED_TIMES or t in times:
                return "INVALID", None
            times.add(t)
            values = [float(row[k]) for k in ("ax", "ay") if row[k].strip()]
            if any(not math.isfinite(v) for v in values):
                return "INVALID", None
            if len(values) == 2:
                magnitudes.append(math.hypot(*values))
        except (ValueError, TypeError, KeyError, AttributeError):
            return "INVALID", None
    if len(magnitudes) < SAMPLES * (1 - MAX_MISSING_FRACTION):
        return "UNKNOWN", None
    return "VALID", (math.sqrt(statistics.mean(v*v for v in magnitudes)), max(magnitudes))


def detect_sensor(rows):
    windows = defaultdict(list)
    for row in rows:
        if row["window"] not in {"REFERENCE", "POST_EVENT"}:
            return "INVALID"
        windows[row["window"], row["window_id"]].append(row)
    references, post = [], []
    for (kind, _), samples in windows.items():
        status, features = window_features(samples)
        if status == "INVALID":
            return status
        if status == "VALID":
            (references if kind == "REFERENCE" else post).append(features)
    if len(references) < 2 or len(post) != 1:
        return "UNKNOWN"
    for i, observed in enumerate(post[0]):
        baseline = [reference[i] for reference in references]
        deviation = abs(observed - statistics.mean(baseline)) / max(statistics.stdev(baseline), EPSILON)
        if deviation >= Z_THRESHOLD:
            return "ANOMALY"
    return "NO_ANOMALY"


def sensor_statuses(buildings, sensor_rows):
    grouped = defaultdict(list)
    for row in sensor_rows:
        grouped[row["building_id"]].append(row)
    return {
        b["building_id"]: detect_sensor(grouped[b["building_id"]]) if str(b["has_sensor"]) == "1" else "UNKNOWN"
        for b in buildings
    }


def damage_class(value):
    if value is None or str(value).strip() == "":
        return None
    normalized = str(value).strip().upper().replace(" ", "_")
    aliases = {
        "0": 0, "NO_DAMAGE": 0, "NO_VISIBLE_DAMAGE": 0,
        "1": 1, "MINOR": 1, "LIGHT": 1,
        "2": 2, "MODERATE": 2,
        "3": 3, "SEVERE": 3, "HEAVY": 3,
    }
    if normalized not in aliases:
        raise ValueError(f"Unknown predicted_damage: {value!r}")
    return aliases[normalized]


def review_priority(damage, sensor):
    if damage == 3:
        return 3, "HIGH_PRIORITY_REVIEW"
    if sensor == "ANOMALY":
        if damage in (0, 1):
            return 3, "CONFLICTING_EVIDENCE"
        return 3, "HIGH_PRIORITY_REVIEW"
    if damage in (1, 2):
        return 2, "REVIEW_REQUIRED"
    if sensor == "INVALID":
        return 2, "SENSOR_DATA_QUALITY_REVIEW"
    if damage == 0:
        return 1, "NO_ANOMALY_OBSERVED" if sensor == "NO_ANOMALY" else "IMAGE_ONLY"
    return 0, "WAITING_FOR_EVIDENCE"


def build_priority(buildings, statuses, predictions, *, sensor_received, photo_received):
    """Use only released reports. Received sets contain building IDs."""
    results = []
    for b in buildings:
        bid = b["building_id"]
        sensor = statuses.get(bid, "UNKNOWN") if bid in sensor_received else "UNKNOWN"
        damage = damage_class(predictions.get(bid)) if bid in photo_received else None
        priority, review = review_priority(damage, sensor)
        results.append(dict(zip(FIELDS, (bid, sensor, damage, priority, review))))
    return sorted(results, key=lambda row: (-row["priority"], row["building_id"]))


def main():
    parser = argparse.ArgumentParser(description="Offline inspection priority table after all reports are available.")
    parser.add_argument("--buildings", default="data/scenario/buildings.csv")
    parser.add_argument("--sensors", default="data/sensor/sensor_data.csv")
    parser.add_argument("--predictions", required=True)
    parser.add_argument("--output", default="data/sensor/building_priorities.csv")
    args = parser.parse_args()
    buildings = read_csv(args.buildings)
    statuses = sensor_statuses(buildings, read_csv(args.sensors))
    predictions = {r["building_id"]: r["predicted_damage"] for r in read_csv(args.predictions)}
    results = build_priority(buildings, statuses, predictions,
                             sensor_received=set(statuses), photo_received=set(predictions))
    with Path(args.output).open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(results)


if __name__ == "__main__":
    main()
