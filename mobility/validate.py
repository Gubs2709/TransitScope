"""Validate relational GTFS and observations; quarantine unusable records."""
import hashlib
from datetime import datetime, timedelta
from .io import read_csv


def seconds(value):
    parts = value.split(':')
    if len(parts) != 3:
        raise ValueError('GTFS time must have three parts')
    h, m, s = map(int, parts)
    if h < 0 or not 0 <= m < 60 or not 0 <= s < 60:
        raise ValueError('Invalid GTFS time')
    return h*3600+m*60+s


def unique(rows, key):
    result = {r[key]: r for r in rows}
    if len(result) != len(rows):
        raise ValueError(f'Duplicate {key} in static feed')
    return result


def validate(raw):
    import json
    manifest = json.loads((raw/'manifest.json').read_text())
    for name, expected in manifest['hashes'].items():
        if hashlib.sha256((raw/name).read_bytes()).hexdigest() != expected:
            raise ValueError(f'Raw checksum mismatch: {name}')
    routes = unique(read_csv(raw/'routes.txt'), 'route_id')
    stops = unique(read_csv(raw/'stops.txt'), 'stop_id')
    trips = unique(read_csv(raw/'trips.txt'), 'trip_id')
    for stop in stops.values():
        if not (-90 <= float(stop['stop_lat']) <= 90 and -180 <= float(stop['stop_lon']) <= 180):
            raise ValueError('Invalid coordinates')
    schedule, sequences = {}, {}
    for row in read_csv(raw/'stop_times.txt'):
        trip = trips[row['trip_id']]
        if trip['route_id'] not in routes or row['stop_id'] not in stops:
            raise ValueError('Orphan static identifier')
        arrival = seconds(row['arrival_time'])
        if seconds(row['departure_time']) < arrival:
            raise ValueError('Departure before arrival')
        key = (row['trip_id'], row['stop_id'])
        if key in schedule:
            raise ValueError('Repeated trip-stop key unsupported by this demo')
        schedule[key] = dict(row, route_id=trip['route_id'], scheduled_seconds=arrival)
        sequences.setdefault(row['trip_id'], []).append((int(row['stop_sequence']), arrival))
    for seq in sequences.values():
        ordered = sorted(seq)
        if len({x[0] for x in seq}) != len(seq) or any(a[1] > b[1] for a,b in zip(ordered, ordered[1:])):
            raise ValueError('Invalid stop sequence or decreasing schedule')
    rank = {trip: {seq: i+1 for i,(seq,_) in enumerate(sorted(entries))} for trip,entries in sequences.items()}
    clean, rejected, seen = [], [], set()
    for row in read_csv(raw/'observations.csv'):
        try:
            key = (row['service_date'], row['trip_id'], row['stop_id'])
            if key in seen:
                raise ValueError('duplicate')
            static = schedule.get(key[1:])
            if static is None:
                raise ValueError('unknown trip/stop')
            day = datetime.strptime(row['service_date'], '%Y-%m-%d')
            if row['status'] not in ('observed', 'cancelled', 'unknown') or row['provenance'] != manifest.get('source_kind', 'synthetic'):
                raise ValueError('invalid status/provenance')
            if manifest.get('service_dates') and row['service_date'] not in manifest['service_dates']:
                raise ValueError('outside source service dates')
            scheduled = day + timedelta(seconds=static['scheduled_seconds'])
            actual = datetime.fromisoformat(row['actual_arrival']) if row['actual_arrival'] else None
            if (row['status'] == 'observed') != (actual is not None):
                raise ValueError('inconsistent status/timestamp')
            delay = (actual-scheduled).total_seconds() if actual else None
            quality_flag = 'valid'
            if delay is not None and not -3600 <= delay <= 14400:
                rejected.append(dict(row,reason='implausible delay'))
                row = dict(row,actual_arrival='',status='unknown')
                delay = None
                quality_flag = 'invalid_actual_timestamp'
                # Preserve the scheduled call and its denominator; reject only the untrusted payload.
            seen.add(key)
            stop = stops[row['stop_id']]
            clean.append(dict(row, quality_flag=quality_flag, route_id=static['route_id'],
                              direction_id=int(trips[row['trip_id']].get('direction_id', 0)),
                              stop_sequence=rank[row['trip_id']][int(static['stop_sequence'])],
                              source_stop_sequence=int(static['stop_sequence']),
                              expected_stop_count=len(sequences[row['trip_id']]),
                              cancellation_labels_available=manifest.get('cancellation_labels_available', True),
                              scheduled_arrival=scheduled.isoformat(), scheduled_seconds=static['scheduled_seconds'],
                              hour=min(x[1] for x in sequences[row['trip_id']])//3600, delay_seconds=delay,
                              stop_lat=float(stop['stop_lat']), stop_lon=float(stop['stop_lon']), stop_name=stop['stop_name']))
        except (ValueError, KeyError, TypeError) as exc:
            rejected.append(dict(row, reason=str(exc)))
    # A missing observation is unknown, never silently counted as a cancellation.
    expected = manifest.get('expected_calls', manifest['days'] * len(schedule))
    if len(clean) != expected:
        raise ValueError(f'Incomplete observation grid: expected {expected}, got {len(clean)}')
    return clean, rejected, list(routes.values()), list(stops.values())
