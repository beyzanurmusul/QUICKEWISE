"""QUAKEWISE sentetik senaryo veri seti ureticisi (yalnizca standart kutuphane).

Kullanim (repo kok dizininden):
    python src/scenario/generate_scenario.py

Tum veriler SENTETIKTIR; gercek bir sehri, binayi veya olayi temsil etmez.
Ayni seed her zaman ayni dosyalari uretir.
"""
import argparse
import csv
import math
import random
from pathlib import Path

from names import (BUILDING_NAMES, CENTER_NAME, MAIN_ROAD_NAMES,
                   NEIGHBORHOOD_NAMES, STREETS, TEAM_NAMES)

DEFAULT_SEED = 42
DEFAULT_OUT = Path(__file__).resolve().parents[2] / "data" / "scenario"

SPEED_KMH = 20.0  # varsayim: deprem sonrasi ortalama arac hizi
CENTER_ID = "C01"
CENTER_XY = (2.0, 1.6)  # km, kurgusal duzlem koordinati

# Mahalle -> sol alt kosedeki kavsagin (x, y) konumu, km
NEIGHBORHOODS = {"N1": (0.0, 0.0), "N2": (3.2, 0.0), "N3": (1.6, 3.0)}
BUILDINGS_PER_NEIGHBORHOOD = 10
SENSORS_PER_NEIGHBORHOOD = {"N1": 7, "N2": 7, "N3": 6}  # toplam 20
GRID_COLS, GRID_ROWS, SPACING_KM = 3, 2, 0.5

# Mahalleler ve merkez arasindaki ana yollar. Kavsak adi: <mahalle>-J<1..6>
#   J4 J5 J6
#   J1 J2 J3
MAIN_LINKS = [
    (CENTER_ID, "N1-J6"),
    (CENTER_ID, "N2-J4"),
    (CENTER_ID, "N3-J2"),
    ("N1-J3", "N2-J1"),
    ("N2-J4", "N3-J3"),
]

# (dakika, olay, yolun iki ucu). Dakika 40-55 arasinda N3'e hicbir yol yoktur;
# boylece "ulasilamayan gorev beklemeli" kurali test edilebilir.
ROAD_SCHEDULE = [
    (12, "ROAD_CLOSURE", ("N1-J2", "N1-J3")),
    (25, "ROAD_CLOSURE", (CENTER_ID, "N3-J2")),
    (40, "ROAD_CLOSURE", ("N2-J4", "N3-J3")),
    (55, "ROAD_REOPEN", ("N2-J4", "N3-J3")),
    (60, "ROAD_CLOSURE", (CENTER_ID, "N2-J4")),
    (75, "ROAD_REOPEN", ("N1-J2", "N1-J3")),
    (90, "ROAD_REOPEN", (CENTER_ID, "N3-J2")),
]

TEAM_COUNT = 5
OCCUPANCY_TIME_FACTOR = 0.85  # varsayim: deprem gece oluyor (cogu kisi evde)
DELAYED_SENSOR_COUNT = 4


def build_nodes_and_buildings(rng):
    nodes = [(CENTER_ID, "CENTER", "", *CENTER_XY)]
    for nb, (ox, oy) in NEIGHBORHOODS.items():
        for r in range(GRID_ROWS):
            for c in range(GRID_COLS):
                nodes.append((f"{nb}-J{r * GRID_COLS + c + 1}", "JUNCTION", nb,
                              ox + c * SPACING_KM, oy + r * SPACING_KM))

    junctions = {n[0]: n for n in nodes if n[1] == "JUNCTION"}
    buildings, access_links = [], []
    number = 1
    for nb in NEIGHBORHOODS:
        local = [j for j in junctions if j.startswith(nb)]
        # Her kavsaga en az bir bina, kalan 4 bina rastgele
        attach = local + rng.sample(local, BUILDINGS_PER_NEIGHBORHOOD - len(local))
        rng.shuffle(attach)
        sensored = set(rng.sample(range(BUILDINGS_PER_NEIGHBORHOOD),
                                  SENSORS_PER_NEIGHBORHOOD[nb]))
        for i, junction in enumerate(attach):
            bid = f"B{number:03d}"
            node_id = f"NODE-{bid}"
            _, _, _, jx, jy = junctions[junction]
            angle = rng.uniform(0, 2 * math.pi)
            dist = rng.uniform(0.08, 0.20)
            nodes.append((node_id, "BUILDING", nb,
                          jx + dist * math.cos(angle), jy + dist * math.sin(angle)))
            buildings.append({"building_id": bid, "neighborhood": nb,
                              "node_id": node_id, "has_sensor": int(i in sensored)})
            access_links.append((junction, node_id))
            number += 1
    return nodes, buildings, access_links


def build_roads(rng, nodes, access_links):
    xy = {n[0]: (n[3], n[4]) for n in nodes}
    links = []
    for nb in NEIGHBORHOODS:
        j = lambda k: f"{nb}-J{k}"
        links += [(j(a), j(b), "LOCAL") for a, b in
                  [(1, 2), (2, 3), (4, 5), (5, 6), (1, 4), (2, 5), (3, 6)]]
    links += [(a, b, "MAIN") for a, b in MAIN_LINKS]
    links += [(a, b, "ACCESS") for a, b in access_links]

    roads = []
    for idx, (a, b, kind) in enumerate(links, start=1):
        km = math.dist(xy[a], xy[b])
        minutes = km / SPEED_KMH * 60 * rng.uniform(1.0, 1.3)
        roads.append({"edge_id": f"E{idx:03d}", "from_node": a, "to_node": b,
                      "travel_min": f"{max(minutes, 0.1):.2f}", "road_type": kind})
    return roads


def street_names(junction):
    """Kavsaktan gecen (yatay, dikey) yollarin adlari."""
    nb, number = junction.split("-J")
    row, col = divmod(int(number) - 1, GRID_COLS)
    return STREETS[nb][0][row], STREETS[nb][1][col]


def add_names(rng, nodes, buildings, access_links, node_rows, roads):
    """Gorunen adlari ve adresleri ekler; ID, sure ve olaylari degistirmez."""
    xy = {n[0]: (n[3], n[4]) for n in nodes}
    junction_of = {node: junction for junction, node in access_links}
    apartment_names = rng.sample(BUILDING_NAMES, len(buildings))
    next_door = {}
    for b, apartment in zip(buildings, apartment_names):
        junction = junction_of[b["node_id"]]
        horizontal, vertical = street_names(junction)
        dx = xy[b["node_id"]][0] - xy[junction][0]
        dy = xy[b["node_id"]][1] - xy[junction][1]
        # Bina hangi yol eksenine daha yakinsa adresi o yoldadir
        street = horizontal if abs(dy) <= abs(dx) else vertical
        key = (b["neighborhood"], street)
        next_door[key] = next_door.get(key, rng.randrange(1, 8, 2) - 2) + 2
        b["building_name"] = f"{apartment} Apartmanı"
        b["street"] = street
        b["door_no"] = next_door[key]

    building_name = {b["node_id"]: b["building_name"] for b in buildings}
    for row in node_rows:
        node_id = row["node_id"]
        if row["node_type"] == "CENTER":
            row["node_name"] = CENTER_NAME
        elif row["node_type"] == "BUILDING":
            row["node_name"] = building_name[node_id]
        else:
            horizontal, vertical = street_names(node_id)
            row["node_name"] = f"{horizontal} - {vertical} Kavşağı"

    main_name = dict(zip(MAIN_LINKS, MAIN_ROAD_NAMES))
    for road in roads:
        a, b = road["from_node"], road["to_node"]
        if road["road_type"] == "MAIN":
            road["road_name"] = main_name[(a, b)]
        elif road["road_type"] == "ACCESS":
            road["road_name"] = f"{building_name[b]} Giriş Yolu"
        else:
            (road["road_name"],) = set(street_names(a)) & set(street_names(b))


def build_occupancy(rng, buildings):
    return [{"building_id": b["building_id"],
             "units": rng.randint(6, 40),
             "people_per_unit": f"{rng.uniform(2.2, 4.0):.1f}",
             "time_factor": f"{OCCUPANCY_TIME_FACTOR:.2f}"} for b in buildings]


def build_teams():
    return [{"team_id": f"T{i:02d}", "team_name": TEAM_NAMES[i - 1],
             "center_id": CENTER_ID,
             "node_id": CENTER_ID, "state": "AVAILABLE"}
            for i in range(1, TEAM_COUNT + 1)]


def build_events(rng, buildings, roads):
    """time_min: bilginin sisteme ulastigi an. observed_min: olcumun/olayin ani."""
    events = []

    def add(time_min, observed_min, event_type, target_id):
        events.append((time_min, observed_min, event_type, target_id))

    for b in buildings:
        received = rng.randint(3, 90)
        add(received, max(1, received - rng.randint(1, 10)),
            "PHOTO_REPORT", b["building_id"])

    sensored = [b["building_id"] for b in buildings if b["has_sensor"]]
    delayed = set(rng.sample(sensored, DELAYED_SENSOR_COUNT))
    for bid in sensored:
        received = rng.randint(30, 80) if bid in delayed else rng.randint(2, 15)
        add(received, 1, "SENSOR_REPORT", bid)

    edge_of = {frozenset((r["from_node"], r["to_node"])): r["edge_id"] for r in roads}
    for minute, event_type, ends in ROAD_SCHEDULE:
        add(minute, max(0, minute - rng.randint(0, 3)), event_type,
            edge_of[frozenset(ends)])

    events.sort(key=lambda e: (e[0], e[2], e[3]))
    return [{"event_id": f"EV{i:03d}", "time_min": t, "observed_min": o,
             "event_type": k, "target_id": x}
            for i, (t, o, k, x) in enumerate(events, start=1)]


def write_csv(path, rows):
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def generate(seed, out_dir):
    # Her dosya kendi rastgele akisini kullanir: ornegin doluluk kurallarini
    # degistirmek bina listesini veya olay zamanlarini bozmaz.
    stream = lambda name: random.Random(f"{seed}-{name}")
    nodes, buildings, access = build_nodes_and_buildings(stream("buildings"))
    roads = build_roads(stream("roads"), nodes, access)
    node_rows = [{"node_id": i, "node_type": t, "neighborhood": nb,
                  "x_km": f"{x:.3f}", "y_km": f"{y:.3f}"} for i, t, nb, x, y in nodes]
    add_names(stream("names"), nodes, buildings, access, node_rows, roads)
    tables = {
        "neighborhoods.csv": [{"neighborhood_id": i, "neighborhood_name": n}
                              for i, n in NEIGHBORHOOD_NAMES.items()],
        "buildings.csv": buildings,
        "occupancy.csv": build_occupancy(stream("occupancy"), buildings),
        "nodes.csv": node_rows,
        "roads.csv": roads,
        "teams.csv": build_teams(),
        "events.csv": build_events(stream("events"), buildings, roads),
    }
    out_dir.mkdir(parents=True, exist_ok=True)
    for name, rows in tables.items():
        write_csv(out_dir / name, rows)
        print(f"{name:18s} {len(rows)} satir")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=DEFAULT_SEED)
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    args = parser.parse_args()
    generate(args.seed, args.out)
