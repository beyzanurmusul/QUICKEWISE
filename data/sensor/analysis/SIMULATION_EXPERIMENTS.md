# QUAKEWISE simulation experiments

The six scenarios and the three policies are configured by
`src/sensor/experiment_config.py`. The 18 runs will be executed by the shared
event engine when Yasin integrates it. No simulation outcomes are reported here.

| Scenario | Teams | Road events | Report delay | Predictions |
|---|---:|---|---:|---|
| S1_BASELINE | 5 | off | 0 min | supplied |
| S2_LIMITED_TEAMS | 3 | off | 0 min | supplied |
| S3_MORE_TEAMS | 7 | off | 0 min | supplied |
| S4_ROAD_CLOSURES | 5 | original | 0 min | supplied |
| S5_DELAYED_REPORTS | 5 | off | +10 min | supplied |
| S6_HIGH_DEMAND | 5 | off | 0 min | synthetic severe for every building |

All runs within a scenario must use the same evidence release times, initial
positions, service-time assumptions, observation horizon and random seed.
The proposed initial horizon is 180 minutes; agree on service duration and
mission completion rules with Yasin before running. In S6, the stress-test
predictions are synthetic, and become available only on PHOTO_REPORT events.
Use the actual image prediction CSV for the other scenarios once supplied.

## Integration

From the repository root:

```python
from src.sensor.experiment_config import prepare_scenario, experiment_plan
from src.sensor.dispatch_policies import dispatch
from src.sensor.simulation_kpis import calculate_kpis
```

Loop over `experiment_plan()`; call `prepare_scenario(name, buildings, teams,
events, predictions)` to obtain each run's independent inputs. The simulation
calls `dispatch(policy, priorities, buildings, teams, roads, open_edge_ids=...,
eligible_building_ids=..., assigned_building_ids=..., report_times=...)` after
processing all events at a timestamp. Keep `report_times` as the first received
report time for each eligible building, in simulation minutes.

The application should supply the following records at the selected horizon.

**Mission records — one per actionable building (including unassigned):**

| Field | Meaning |
|---|---|
| building_id | Unique task ID |
| ready_min | Time first actionable evidence was available |
| dispatch_min | First assignment start, or null |
| arrival_min | First team arrival, or null |
| completion_min | Task completion, or null |
| high_priority | Boolean: high priority at first actionable evidence, policy-independent |
| travel_min | Actual accumulated travel time up to the horizon |
| replan_count | Actual route recalculation count |

**Team busy intervals:** `team_id, start_min, end_min`. Include travel,
assigned waiting and service time; clip intervals to the observation horizon,
with no overlap per team.

Call `calculate_kpis(missions, team_intervals, team_ids=..., horizon_min=...)`.
Waiting is dispatch minus readiness and averages only dispatched tasks.
Response is arrival minus readiness and averages only arrived tasks.
High-priority response uses the fixed high-priority cohort; report its served
count as well. Unserved means no arrival at the horizon. Completion is counted
separately. Utilization is one hundred times total busy minutes divided by
team count times horizon. Empty averages are null, not zero.

Configuration and KPI arithmetic were tested against synthetic fixtures and the
repository scenario inputs. Actual performance comparison requires execution
with the integrated simulation engine.
