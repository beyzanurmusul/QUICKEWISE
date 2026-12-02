"""Generate synthetic QUAKEWISE accelerometer readings.

Ax and ay are in m/s². Time zero starts the post-event window.
scenario is a ground-truth label for evaluation, not a detector input.
quality describes sample integrity, independently of vibration amplitude.
"""
import argparse
import csv
import math
import random
from pathlib import Path

SAMPLE_RATE_HZ = 50
WINDOW_SAMPLES = 10 * SAMPLE_RATE_HZ
SCENARIOS = ("normal", "anomaly", "missing", "invalid", "no_sensor")
FIELDS = (
    "building_id", "time_s", "ax", "ay", "phase", "sensor_available",
    "quality", "scenario", "source",
)


def read_building_ids(path):
    if path is None:
        return [f"B{i:03d}" for i in range(1, 31)]
    with path.open(encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)
        if "building_id" not in (reader.fieldnames or []):
            raise ValueError("buildings.csv requires a building_id column.")
        ids = [row["building_id"].strip() for row in reader]
    if not ids or "" in ids or len(ids) != len(set(ids)):
        raise ValueError("building_id values must be nonempty and unique.")
    return ids


def generate_rows(building_ids, seed):
    rng = random.Random(seed)
    for index, building_id in enumerate(building_ids):
        scenario = SCENARIOS[index % len(SCENARIOS)]
        if scenario == "no_sensor":
            yield building_id, "", "", "", "", 0, "NO_SENSOR", scenario, "synthetic"
            continue

        frequency = rng.uniform(1.6, 3.4)
        amplitude = rng.uniform(0.035, 0.075)
        phase_offset = rng.uniform(0, math.tau)
        for sample in range(-WINDOW_SAMPLES, WINDOW_SAMPLES):
            time_s = sample / SAMPLE_RATE_HZ
            post_event = sample >= 0
            phase = "post_event" if post_event else "reference"
            angle = math.tau * frequency * time_s + phase_offset
            ax = amplitude * math.sin(angle) + rng.gauss(0, 0.012)
            ay = 0.8 * amplitude * math.cos(angle) + rng.gauss(0, 0.012)
            if post_event and scenario == "anomaly":
                ringing = 0.65 * math.exp(-time_s / 5)
                wave = math.tau * 5.5 * time_s
                ax += ringing * math.sin(wave)
                ay += 0.6 * ringing * math.cos(wave)

            ax, ay = f"{ax:.6f}", f"{ay:.6f}"
            quality = "VALID"
            if post_event and scenario == "missing" and 100 <= sample < 200:
                ax, ay, quality = "", "", "MISSING"
            if post_event and scenario == "invalid" and 100 <= sample < 200:
                ax, ay, quality = "INVALID", "", "INVALID"

            yield (
                building_id, f"{time_s:.2f}", ax, ay, phase, 1,
                quality, scenario, "synthetic",
            )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("sensor_data.csv"))
    parser.add_argument("--buildings", type=Path, help="Optional CSV with building_id.")
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    try:
        building_ids = read_building_ids(args.buildings)
    except (OSError, ValueError, AttributeError) as error:
        parser.error(str(error))

    if args.buildings and args.buildings.resolve() == args.output.resolve():
        parser.error("Output must differ from the buildings input.")

    with args.output.open("w", encoding="utf-8", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(FIELDS)
        writer.writerows(generate_rows(building_ids, args.seed))


if __name__ == "__main__":
    main()
