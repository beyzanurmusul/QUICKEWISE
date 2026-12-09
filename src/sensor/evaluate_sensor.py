"""Evaluate the synthetic sensor scenarios and write reproducible charts and metrics.

Run from the repository root: python src/sensor/evaluate_sensor.py
Requires matplotlib for chart export.
"""
import csv
from collections import Counter
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from sensor_priority import read_csv, sensor_statuses

LABEL_TO_STATUS = {
    "NORMAL": "NO_ANOMALY",
    "ANOMALY": "ANOMALY",
    "MISSING": "UNKNOWN",
    "INVALID": "INVALID",
}
STATUSES = ("NO_ANOMALY", "ANOMALY", "UNKNOWN", "INVALID")


def main():
    buildings = read_csv("data/scenario/buildings.csv")
    rows = read_csv("data/sensor/sensor_data.csv")
    labels = read_csv("data/sensor/sensor_labels.csv")
    actual = sensor_statuses(buildings, rows)
    post_labels = {r["building_id"]: r["scenario"] for r in labels
                   if r["window"] == "POST_EVENT"}
    expected = {b["building_id"]: LABEL_TO_STATUS[post_labels[b["building_id"]]]
                if b["has_sensor"] == "1" else "UNKNOWN" for b in buildings}

    output = Path("data/sensor/analysis")
    output.mkdir(parents=True, exist_ok=True)
    with (output / "sensor_evaluation.csv").open("w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow(("building_id", "scenario", "expected_status", "detected_status", "match"))
        for bid in sorted(expected):
            writer.writerow((bid, post_labels.get(bid, "NO_SENSOR"), expected[bid],
                             actual[bid], int(expected[bid] == actual[bid])))

    matrix = Counter((expected[bid], actual[bid]) for bid in expected)
    with (output / "sensor_confusion_matrix.csv").open("w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow(("expected_status", *STATUSES))
        for status in STATUSES:
            writer.writerow((status, *(matrix[status, detected] for detected in STATUSES)))

    fig, axes = plt.subplots(2, 2, figsize=(11, 6), sharex=True, sharey=True, constrained_layout=True)
    for row_index, scenario in enumerate(("NORMAL", "ANOMALY")):
        bid = next(b for b, label in sorted(post_labels.items()) if label == scenario)
        for column, (window, window_id) in enumerate((("REFERENCE", "1"), ("POST_EVENT", "6"))):
            ax = axes[row_index, column]
            samples = [r for r in rows if r["building_id"] == bid and
                       r["window"] == window and r["window_id"] == window_id]
            t = [float(r["time_s"]) for r in samples]
            for axis, color in (("ax", "#2563eb"), ("ay", "#d97706")):
                ax.plot(t, [float(r[axis]) for r in samples], label=axis, color=color, linewidth=.8)
            ax.set_title(f"{bid} • {scenario.title()} • {window.replace('_', ' ').title()}")
            ax.set_xlabel("Time (s)")
            ax.set_ylabel("Acceleration (m/s²)")
            ax.grid(alpha=.2)
            ax.legend(loc="upper right")
    fig.suptitle("Synthetic acceleration signals: reference and post-event windows", fontsize=14)
    fig.savefig(output / "sensor_signals.png", dpi=180)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(7, 5.5), constrained_layout=True)
    values = [[matrix[a, b] for b in STATUSES] for a in STATUSES]
    image = ax.imshow(values, cmap="Blues", vmin=0)
    for i, row in enumerate(values):
        for j, value in enumerate(row):
            ax.text(j, i, str(value), ha="center", va="center",
                    color="white" if value > max(map(max, values)) / 2 else "#172554")
    ax.set_xticks(range(4), STATUSES, rotation=25, ha="right")
    ax.set_yticks(range(4), STATUSES)
    ax.set_xlabel("Detected status")
    ax.set_ylabel("Expected synthetic status")
    ax.set_title("Sensor scenario verification (30 buildings)")
    fig.colorbar(image, ax=ax, label="Buildings")
    fig.savefig(output / "sensor_confusion_matrix.png", dpi=180)
    plt.close(fig)

    matches = sum(expected[b] == actual[b] for b in expected)
    instrumented = [b["building_id"] for b in buildings if b["has_sensor"] == "1"]
    instrumented_matches = sum(expected[b] == actual[b] for b in instrumented)
    print(f"Scenario agreement: {matches}/{len(buildings)}; instrumented: {instrumented_matches}/{len(instrumented)}")
    print(Counter(actual.values()))


if __name__ == "__main__":
    main()
