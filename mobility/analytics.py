"""Metric definitions shared by the UI, exports and reference pipeline."""
from collections import defaultdict
from statistics import mean, pstdev
from .config import ON_TIME_LOWER, ON_TIME_UPPER


def quantile(values, q):
    values = sorted(values)
    if not values:
        return None
    index = (len(values)-1)*q
    lo = int(index)
    return values[lo] + (values[min(lo+1, len(values)-1)]-values[lo])*(index-lo)


def add_headways(rows):
    from datetime import datetime
    groups = defaultdict(list)
    for row in rows:
        row['actual_headway_seconds'] = None
        row['scheduled_headway_seconds'] = None
        if row['stop_sequence'] == 1:
            # Keep directions and different branch origins separate.
            groups[(row['route_id'], row.get('direction_id',0), row['stop_id'], row['service_date'])].append(row)
    for group in groups.values():
        planned = sorted(group,key=lambda r:r['scheduled_arrival'])
        for a,b in zip(planned,planned[1:]):
            b['scheduled_headway_seconds']=(datetime.fromisoformat(b['scheduled_arrival'])-datetime.fromisoformat(a['scheduled_arrival'])).total_seconds()
        ordered = sorted((r for r in group if r['status']=='observed'),key=lambda r:r['actual_arrival'])
        for a,b in zip(ordered,ordered[1:]):
            b['actual_headway_seconds']=(datetime.fromisoformat(b['actual_arrival'])-datetime.fromisoformat(a['actual_arrival'])).total_seconds()
    return rows


def metrics(rows):
    origins = [r for r in rows if r['stop_sequence'] == 1]
    delays = [r['delay_seconds'] for r in rows if r['delay_seconds'] is not None]
    observed = [r for r in rows if r['status'] == 'observed']
    headways = [r['actual_headway_seconds'] for r in origins if r.get('actual_headway_seconds') is not None]
    cancelled = sum(r['status'] == 'cancelled' for r in origins)
    completed = 0
    trips = defaultdict(list)
    for r in rows:
        trips[(r['service_date'], r['trip_id'])].append(r)
    for group in trips.values():
        # Compare with this trip's schedule, not a fixed number of stops.
        completed += len(group) == group[0].get('expected_stop_count',6) and all(r['status'] == 'observed' for r in group)
    return dict(scheduled_trips=len(origins), observed_calls=len(observed),
                on_time_pct=100*sum(ON_TIME_LOWER <= d <= ON_TIME_UPPER for d in delays)/len(delays) if delays else None,
                median_delay_seconds=quantile(delays, .5), p90_delay_seconds=quantile(delays, .9),
                headway_cv=pstdev(headways)/mean(headways) if headways and mean(headways) else None,
                missed_trip_pct=100*cancelled/len(origins) if origins and all(r.get('cancellation_labels_available',True) for r in origins) else None,
                completion_pct=100*completed/len(trips) if trips else None,
                observed_stop_coverage_pct=100*len({r['stop_id'] for r in observed})/len({r['stop_id'] for r in rows}) if rows else None,
                unknown_call_pct=100*sum(r['status']=='unknown' for r in rows)/len(rows) if rows else None,
                service_supply_proxy=len(origins),
                mean_delay_seconds=mean(delays) if delays else None,
                late_call_pct=100*sum(d>ON_TIME_UPPER for d in delays)/len(delays) if delays else None,
                early_call_pct=100*sum(d<ON_TIME_LOWER for d in delays)/len(delays) if delays else None,
                median_scheduled_headway_seconds=quantile([r['scheduled_headway_seconds'] for r in origins if r.get('scheduled_headway_seconds') is not None], .5))


def aggregate(rows, keys=('route_id', 'hour')):
    groups = defaultdict(list)
    for row in rows:
        groups[tuple(row[k] for k in keys)].append(row)
    return [dict(zip(keys,key), **metrics(group)) for key,group in sorted(groups.items())]


def hotspots(rows):
    return aggregate(rows, ('route_id', 'stop_id', 'stop_name', 'stop_lat', 'stop_lon'))
