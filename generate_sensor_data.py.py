"""Generate synthetic QUAKEWISE accelerometer data using only Python stdlib.

Each sensor has five 10-second reference windows and one 10-second
post-event window. Every window starts at 0 s and samples at 50 Hz.
Accelerations are in m/s². Labels are for evaluation only.
"""
import argparse
import csv
import math
import random
from pathlib import Path

SAMPLE_RATE_HZ = 50
WINDOW_SAMPLES = 10 * SAMPLE_RATE_HZ
REFERENCE_WINDOWS = 5
DATA_FIELDS = ("building_id", "window", "window_id", "time_s", "ax", "ay")
LABEL_FIELDS = ("building_id", "window", "window_id", "scenario")


def read_sensor_ids(path):
    with path.open(encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)
        if not {"building_id", "has_sensor"}.issubset(reader.fieldnames or []):
            raise ValueError("buildings.csv requires building_id and has_sensor.")
        buildings = {}
        for row in reader:
            building_id = (row["building_id"] or "").strip()
            has_sensor = (row["has_sensor"] or "").strip()
            if not building_id or building_id in buildings or has_sensor not in {"0", "1"}:
                raise ValueError("Expected unique building IDs and has_sensor values of 0 or 1.")
            buildings[building_id] = has_sensor == "1"
    if not buildings:
        raise ValueError("buildings.csv has no building records.")
    return sorted(building_id for building_id, available in buildings.items() if available)


def generate_window(rng, building_id, window, window_id, scenario, frequency, amplitude):
    phase = rng.uniform(0, math.tau)
    for sample in range(WINDOW_SAMPLES):
        time_s = sample / SAMPLE_RATE_HZ
        angle = math.tau * frequency * time_s + phase
        ax = amplitude * math.sin(angle) + rng.gauss(0, 0.012)
        ay = 0.8 * amplitude * math.cos(angle) + rng.gauss(0, 0.012)
        if scenario == "ANOMALY":
            ringing = 0.65 * math.exp(-time_s / 5)
            wave = math.tau * 5.5 * time_s
            ax += ringing * math.sin(wave)
            ay += 0.6 * ringing * math.cos(wave)

        x, y = f"{ax:.6f}", f"{ay:.6f}"
        if 100 <= sample < 200:
            if scenario == "MISSING":
                x, y = "", ""
            elif scenario == "INVALID":
                x = "INVALID"
        yield building_id, window, window_id, f"{time_s:.2f}", x, y


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--buildings", type=Path, default=Path("data/scenario/buildings.csv"))
    parser.add_argument("--output-dir", type=Path, default=Path("data/sensor"))
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    data_path = args.output_dir / "sensor_data.csv"
    label_path = args.output_dir / "sensor_labels.csv"
    if args.buildings.resolve() in {data_path.resolve(), label_path.resolve()}:
        parser.error("Building input must differ from both output files.")

    try:
        sensor_ids = read_sensor_ids(args.buildings)
        args.output_dir.mkdir(parents=True, exist_ok=True)
        rng = random.Random(args.seed)
        post_scenarios = ("NORMAL", "NORMAL", "ANOMALY", "ANOMALY", "MISSING", "INVALID")

        with data_path.open("w", encoding="utf-8", newline="") as data_file, \
             label_path.open("w", encoding="utf-8", newline="") as label_file:
            data_writer = csv.writer(data_file)
            label_writer = csv.writer(label_file)
            data_writer.writerow(DATA_FIELDS)
            label_writer.writerow(LABEL_FIELDS)
            for index, building_id in enumerate(sensor_ids):
                frequency = rng.uniform(1.6, 3.4)
                amplitude = rng.uniform(0.035, 0.075)
                for window_id in range(1, REFERENCE_WINDOWS + 2):
                    window = "REFERENCE"
                    scenario = "NORMAL"
                    if window_id == REFERENCE_WINDOWS + 1:
                        window = "POST_EVENT"
                        scenario = post_scenarios[index % len(post_scenarios)]
                    data_writer.writerows(generate_window(
                        rng, building_id, window, window_id, scenario, frequency, amplitude,
                    ))
                    label_writer.writerow((building_id, window, window_id, scenario))
    except (OSError, ValueError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
