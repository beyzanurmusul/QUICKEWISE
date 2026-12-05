"""Priority-aware team and shortest-route recommendation for QUAKEWISE."""
import heapq
import math
from collections import defaultdict


def open_graph(roads, open_edge_ids):
    graph = defaultdict(list)
    for road in roads:
        if road["edge_id"] not in open_edge_ids:
            continue
        a, b = road["from_node"], road["to_node"]
        cost = float(road["travel_min"])
        if not math.isfinite(cost) or cost <= 0:
            raise ValueError("Travel times must be positive and finite.")
        edge = road["edge_id"]
        graph[a].append((b, cost, edge))
        graph[b].append((a, cost, edge))
    return graph


def shortest_route(graph, start, destination):
    pending = [(0.0, start, (start,), ())]
    distances = {start: 0.0}
    while pending:
        cost, node, nodes, edges = heapq.heappop(pending)
        if cost > distances[node]:
            continue
        if node == destination:
            return cost, list(nodes), list(edges)
        for neighbor, duration, edge in graph.get(node, []):
            total = cost + duration
            if total < distances.get(neighbor, math.inf):
                distances[neighbor] = total
                heapq.heappush(pending, (total, neighbor, nodes + (neighbor,), edges + (edge,)))
    return None


def recommend_assignments(priorities, buildings, teams, roads, *,
                          open_edge_ids, eligible_building_ids, assigned_building_ids):
    """Recommend a batch based on current simulation state, without mutating it.

    Eligible IDs must have a released report. Caller commits recommendations
    to team/mission state before the next call. Teams share equal capability
    in this initial scenario.
    """
    graph = open_graph(roads, set(open_edge_ids))
    destinations = {b["building_id"]: b["node_id"] for b in buildings}
    available = {t["team_id"]: t for t in teams if t["state"] == "AVAILABLE"}
    eligible = set(eligible_building_ids) - set(assigned_building_ids)
    decisions = []
    for row in sorted(priorities, key=lambda r: (-int(r["priority"]), r["building_id"])):
        bid = row["building_id"]
        if bid not in eligible or int(row["priority"]) <= 0:
            continue
        eligible.remove(bid)
        candidates = []
        for team_id, team in available.items():
            route = shortest_route(graph, team["node_id"], destinations[bid])
            if route is not None:
                minutes, nodes, edges = route
                candidates.append((minutes, team_id, nodes, edges))
        if not candidates:
            decisions.append(dict(building_id=bid, team_id=None, route_nodes=[], route_edges=[],
                                  travel_min=None, status="WAITING_NO_ROUTE" if available else "WAITING_NO_TEAM"))
            continue
        minutes, team_id, nodes, edges = min(candidates)
        del available[team_id]
        decisions.append(dict(building_id=bid, team_id=team_id, route_nodes=nodes, route_edges=edges,
                              travel_min=round(minutes, 3), status="ASSIGNED"))
    return decisions
