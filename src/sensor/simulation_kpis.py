"""Calculate comparable KPIs from a completed discrete-event simulation log."""
import math
import statistics


def number(value, name):
    result = float(value)
    if not math.isfinite(result) or result < 0:
        raise ValueError(f"{name} must be finite and nonnegative")
    return result


def optional_time(row, key, horizon):
    value = row.get(key)
    if value is None or value == "":
        return None
    result = number(value, key)
    if result > horizon:
        raise ValueError(f"{key} exceeds simulation horizon")
    return result


def mean_or_none(values):
    return round(statistics.mean(values), 4) if values else None


def calculate_kpis(missions, team_intervals, *, team_ids, horizon_min):
    """Aggregate logs without inventing completion times for unserved tasks.

    One mission per actionable building, including unassigned buildings.
    Busy intervals are clipped at the horizon by the caller.
    """
    horizon = number(horizon_min, "horizon_min")
    ids = set(team_ids)
    if not horizon or not ids:
        raise ValueError("Positive horizon and at least one team are required.")
    waiting, response, high_response = [], [], []
    served = completed = high_count = high_served = replans = 0
    travel = 0.0
    seen = set()
    for row in missions:
        bid = row["building_id"]
        if bid in seen:
            raise ValueError(f"Duplicate mission for {bid}")
        seen.add(bid)
        ready = optional_time(row, "ready_min", horizon)
        dispatch = optional_time(row, "dispatch_min", horizon)
        arrival = optional_time(row, "arrival_min", horizon)
        finish = optional_time(row, "completion_min", horizon)
        if ready is None:
            raise ValueError("Every mission must have an actionable report time.")
        sequence = [ready, dispatch, arrival, finish]
        for earlier, later in zip(sequence, sequence[1:]):
            if later is not None and (earlier is None or later < earlier):
                raise ValueError(f"Invalid mission time order for {bid}")
        high = str(row["high_priority"]).lower() in {"1", "true"}
        high_count += high
        if dispatch is not None:
            waiting.append(dispatch - ready)
        if arrival is not None:
            served += 1
            response.append(arrival - ready)
            if high:
                high_response.append(arrival - ready)
                high_served += 1
        completed += finish is not None
        travel += number(row["travel_min"], "travel_min")
        count = number(row["replan_count"], "replan_count")
        if not count.is_integer():
            raise ValueError("replan_count must be an integer")
        replans += int(count)
    intervals = {tid: [] for tid in ids}
    for row in team_intervals:
        tid = row["team_id"]
        if tid not in intervals:
            raise ValueError(f"Unknown team {tid}")
        start = optional_time(row, "start_min", horizon)
        end = optional_time(row, "end_min", horizon)
        if start is None or end is None or end < start:
            raise ValueError(f"Invalid busy interval for {tid}")
        intervals[tid].append((start, end))
    busy = 0.0
    for tid, spans in intervals.items():
        previous_end = 0.0
        for start, end in sorted(spans):
            if start < previous_end:
                raise ValueError(f"Overlapping busy intervals for {tid}")
            previous_end = end
            busy += end - start
    return {
        "missions": len(seen),
        "dispatched": len(waiting),
        "arrived": served,
        "completed": completed,
        "unserved": len(seen) - served,
        "high_priority_missions": high_count,
        "high_priority_arrived": high_served,
        "average_waiting_min": mean_or_none(waiting),
        "average_response_min": mean_or_none(response),
        "high_priority_response_min": mean_or_none(high_response),
        "team_utilization_percent": round(100 * busy / (len(ids) * horizon), 4),
        "total_travel_min": round(travel, 4),
        "route_replanning_count": replans,
    }
