"""Deterministic experimental configurations for the QUAKEWISE simulator."""
from .dispatch_policies import POLICIES

SCENARIOS = {
    "S1_BASELINE": (5, False, 0, False),
    "S2_LIMITED_TEAMS": (3, False, 0, False),
    "S3_MORE_TEAMS": (7, False, 0, False),
    "S4_ROAD_CLOSURES": (5, True, 0, False),
    "S5_DELAYED_REPORTS": (5, False, 10, False),
    "S6_HIGH_DEMAND": (5, False, 0, True),
}


def prepare_scenario(name, buildings, teams, events, predictions):
    """Return independent inputs for a run; times are simulation minutes."""
    if name not in SCENARIOS:
        raise ValueError(f"Unknown scenario: {name}")
    count, closures, delay, high_demand = SCENARIOS[name]
    if not teams:
        raise ValueError("At least one initial team is required.")
    scenario_teams = [dict(t) for t in teams[:count]]
    used_ids = {t["team_id"] for t in teams}
    next_id = 1
    while len(scenario_teams) < count:
        tid = f"T{next_id:02d}"
        next_id += 1
        if tid in used_ids:
            continue
        used_ids.add(tid)
        scenario_teams.append(dict(teams[0], team_id=tid,
                                   team_name=f"Experimental team {tid}"))
    scenario_events = []
    for event in events:
        event = dict(event)
        if event["event_type"] in {"ROAD_CLOSURE", "ROAD_REOPEN"}:
            if not closures:
                continue
        elif event["event_type"] in {"PHOTO_REPORT", "SENSOR_REPORT"}:
            event["time_min"] = float(event["time_min"]) + delay
        scenario_events.append(event)
    scenario_events.sort(key=lambda e: (float(e["time_min"]), e["event_id"]))
    scenario_predictions = (
        {b["building_id"]: 3 for b in buildings} if high_demand else dict(predictions)
    )
    return {
        "scenario": name,
        "teams": scenario_teams,
        "events": scenario_events,
        "predictions": scenario_predictions,
        "prediction_source": "SYNTHETIC_STRESS_TEST" if high_demand else "SUPPLIED",
    }


def experiment_plan():
    """Six scenarios crossed with all three dispatch policies."""
    return [(scenario, policy) for scenario in SCENARIOS for policy in POLICIES]
