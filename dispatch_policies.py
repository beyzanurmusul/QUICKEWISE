"""Comparable dispatch policies for the QUAKEWISE simulation experiment.

All policies use the same eligible tasks, available teams and currently open
roads. No policy receives future reports.
"""
from .team_dispatch import open_graph, recommend_assignments, shortest_route


POLICIES = ("FCFS", "NEAREST_TEAM", "QUAKEWISE")


def dispatch(policy, priorities, buildings, teams, roads, *,
             open_edge_ids, eligible_building_ids, assigned_building_ids,
             report_times=None):
    """Return assignment recommendations in the existing team_dispatch schema.

    report_times maps eligible building IDs to their first received report
    time in simulation minutes; it is required for FCFS.
    """
    if policy not in POLICIES:
        raise ValueError(f"Unknown policy: {policy}")
    if policy == "QUAKEWISE":
        return recommend_assignments(
            priorities, buildings, teams, roads, open_edge_ids=open_edge_ids,
            eligible_building_ids=eligible_building_ids,
            assigned_building_ids=assigned_building_ids,
        )

    eligible = set(eligible_building_ids) - set(assigned_building_ids)
    tasks = {r["building_id"] for r in priorities
             if r["building_id"] in eligible and int(r["priority"]) > 0}
    if not tasks:
        return []
    available = {t["team_id"]: t for t in teams if t["state"] == "AVAILABLE"}
    graph = open_graph(roads, set(open_edge_ids))
    destinations = {r["building_id"]: r["node_id"] for r in buildings}
    if policy == "FCFS":
        if report_times is None or not tasks <= set(report_times):
            raise ValueError("FCFS requires first-report times for all eligible tasks.")
    routes = {}
    for bid in sorted(tasks):
        for tid, team in sorted(available.items()):
            route = shortest_route(graph, team["node_id"], destinations[bid])
            if route is not None:
                routes[bid, tid] = route

    def assigned(bid, tid):
        minutes, nodes, edges = routes[bid, tid]
        del available[tid]
        tasks.remove(bid)
        return dict(building_id=bid, team_id=tid, route_nodes=nodes,
                    route_edges=edges, travel_min=round(minutes, 3),
                    status="ASSIGNED")

    def waiting(bid):
        return dict(building_id=bid, team_id=None, route_nodes=[],
                    route_edges=[], travel_min=None,
                    status="WAITING_NO_ROUTE" if available else "WAITING_NO_TEAM")

    decisions = []
    if policy == "FCFS":
        for bid in sorted(tasks, key=lambda b: (float(report_times[b]), b)):
            candidates = [(routes[bid, tid][0], tid) for tid in available
                          if (bid, tid) in routes]
            if candidates:
                decisions.append(assigned(bid, min(candidates)[1]))
            else:
                decisions.append(waiting(bid))
        return decisions

    # Nearest team policy repeatedly picks the globally shortest feasible pair.
    for _, bid, tid in sorted((route[0], bid, tid)
                              for (bid, tid), route in routes.items()):
        if bid in tasks and tid in available:
            decisions.append(assigned(bid, tid))
    decisions.extend(waiting(bid) for bid in sorted(tasks))
    return decisions
