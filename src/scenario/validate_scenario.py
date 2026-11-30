"""Senaryo veri setinin tutarlilik kontrolu.  python src/scenario/validate_scenario.py"""
import csv
import heapq
import sys
from collections import Counter
from pathlib import Path

DATA = Path(__file__).resolve().parents[2] / "data" / "scenario"
errors = []


def load(name):
    with open(DATA / name, encoding="utf-8") as f:
        return list(csv.DictReader(f))


def check(condition, message):
    if not condition:
        errors.append(message)


def reachable(start, edges):
    graph = {}
    for a, b, w in edges:
        graph.setdefault(a, []).append((b, w))
        graph.setdefault(b, []).append((a, w))
    dist, queue = {start: 0.0}, [(0.0, start)]
    while queue:
        d, u = heapq.heappop(queue)
        if d > dist[u]:
            continue
        for v, w in graph.get(u, []):
            if d + w < dist.get(v, float("inf")):
                dist[v] = d + w
                heapq.heappush(queue, (d + w, v))
    return dist


buildings, occupancy = load("buildings.csv"), load("occupancy.csv")
nodes, roads = load("nodes.csv"), load("roads.csv")
teams, events = load("teams.csv"), load("events.csv")

ids = [b["building_id"] for b in buildings]
check(ids == [f"B{i:03d}" for i in range(1, 31)], "ID'ler B001-B030 olmali")
check(sorted(Counter(b["neighborhood"] for b in buildings).values()) == [10, 10, 10],
      "3 mahallede 10'ar bina olmali")
check(Counter(b["has_sensor"] for b in buildings) == {"1": 20, "0": 10},
      "20 sensorlu, 10 sensorsuz bina olmali")
check([o["building_id"] for o in occupancy] == ids, "occupancy ID'leri uyusmuyor")
check(all(int(o["units"]) > 0 and float(o["people_per_unit"]) > 0
          and 0 <= float(o["time_factor"]) <= 1 for o in occupancy),
      "gecersiz doluluk degeri")

hoods = load("neighborhoods.csv")
check({h["neighborhood_id"] for h in hoods} == {b["neighborhood"] for b in buildings}
      and all(h["neighborhood_name"] for h in hoods), "mahalle adlari uyusmuyor")
check(len({b["building_name"] for b in buildings}) == 30, "bina adlari benzersiz olmali")
check(len({(b["neighborhood"], b["street"], b["door_no"]) for b in buildings}) == 30,
      "adresler benzersiz olmali")
check({b["street"] for b in buildings} <= {r["road_name"] for r in roads},
      "bina sokagi yol listesinde yok")
check(all(n["node_name"] for n in nodes) and all(r["road_name"] for r in roads)
      and all(t["team_name"] for t in teams), "bos isim var")

node_ids = {n["node_id"] for n in nodes}
check(len(node_ids) == len(nodes), "tekrarlanan node_id")
check(all(b["node_id"] in node_ids for b in buildings), "bina node'u tanimsiz")
check(all(r["from_node"] in node_ids and r["to_node"] in node_ids
          and float(r["travel_min"]) > 0 for r in roads), "gecersiz yol")
edge_ids = {r["edge_id"] for r in roads}
check(len(edge_ids) == len(roads), "tekrarlanan edge_id")
check(len(teams) == 5 and len({t["center_id"] for t in teams}) == 1,
      "tek merkez ve 5 ekip olmali")
check(all(t["node_id"] in node_ids for t in teams), "ekip node'u tanimsiz")

times = [int(e["time_min"]) for e in events]
check(times == sorted(times), "olaylar zaman sirasinda degil")
check(len({e["event_id"] for e in events}) == len(events), "tekrarlanan event_id")
check(all(0 <= int(e["observed_min"]) <= int(e["time_min"]) for e in events),
      "observed_min, time_min'den buyuk olamaz")
targets = lambda kind: sorted(e["target_id"] for e in events if e["event_type"] == kind)
check(targets("PHOTO_REPORT") == ids, "her binanin tam 1 fotograf olayi olmali")
check(targets("SENSOR_REPORT") == [b["building_id"] for b in buildings
      if b["has_sensor"] == "1"], "sensor olaylari yalniz sensorlu binalarda olmali")

# Yol olaylarini sirayla uygula ve her adimda erisilebilirligi raporla
closed = set()
start = teams[0]["node_id"]


def unreachable_buildings():
    open_edges = [(r["from_node"], r["to_node"], float(r["travel_min"]))
                  for r in roads if r["edge_id"] not in closed]
    dist = reachable(start, open_edges)
    return [b["building_id"] for b in buildings if b["node_id"] not in dist]


check(not unreachable_buildings(), "baslangicta tum binalar erisilebilir olmali")
for e in events:
    if not e["event_type"].startswith("ROAD_"):
        continue
    edge = e["target_id"]
    check(edge in edge_ids, f"tanimsiz yol: {edge}")
    if e["event_type"] == "ROAD_CLOSURE":
        check(edge not in closed, f"zaten kapali yol: {edge}")
        closed.add(edge)
    else:
        check(edge in closed, f"kapali olmayan yol aciliyor: {edge}")
        closed.discard(edge)
    print(f"dk {e['time_min']:>3} {e['event_type']:12s} {edge}  "
          f"ulasilamayan bina: {len(unreachable_buildings())}")

if errors:
    print("\nHATA:\n- " + "\n- ".join(errors))
    sys.exit(1)
print("\nTum kontroller basarili.")
