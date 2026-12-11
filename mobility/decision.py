"""Transparent headway scenarios. No predictive claims from fabricated labels."""
import math


def scenario(headway_minutes=20, cycle_minutes=60, fleet=3, cv=0.2):
    if not all(math.isfinite(v) for v in [headway_minutes,cycle_minutes,fleet,cv]) or not 2 <= headway_minutes <= 60 or not 10 <= cycle_minutes <= 180 or not 1 <= fleet <= 50 or int(fleet) != fleet or not 0 <= cv <= 3:
        raise ValueError('Scenario parameters outside supported ranges')
    required = math.ceil(cycle_minutes/headway_minutes)
    # Renewal waiting formula assumes random arrivals and independent headways.
    return dict(headway_minutes=headway_minutes, cycle_minutes=cycle_minutes, available_fleet=fleet,
                required_fleet=required, feasible=required <= fleet,
                departures_per_hour=60/headway_minutes,
                expected_wait_minutes=headway_minutes*(1+cv**2)/2,
                assumptions='Illustrative renewal model: random passenger arrivals, fixed cycle time, no capacity/dwell/traffic feedback. CV held fixed; not an intervention forecast.')


def compare(headway, cycle, fleet, cv, baseline_headway=20):
    baseline = scenario(baseline_headway, cycle, fleet, cv)
    proposed = scenario(headway, cycle, fleet, cv)
    return dict(baseline=baseline, proposed=proposed,
                wait_change_minutes=proposed['expected_wait_minutes']-baseline['expected_wait_minutes'],
                recommendation='Feasible under stated assumptions; review operationally.' if proposed['feasible'] else 'Infeasible with this fleet; add vehicles or increase headway.')
