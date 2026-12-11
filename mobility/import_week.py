"""Import seven genuine MBTA service dates with date-specific exact GTFS joins."""
import argparse
import csv
import hashlib
import io
import json
import tempfile
import zipfile
from collections import defaultdict
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo
from .config import ROOT, DATA
from .io import read_csv, write_csv, write_json

SOURCE = ROOT/'data/source/mbta_week'
KIND = 'mbta_lamp_weekly_performance'
TIMEZONE = 'America/New_York'


def import_week(source=SOURCE, root=DATA):
    source, root = Path(source), Path(root)
    if (root/'raw').exists():
        raise FileExistsError('Raw directory already exists; choose a new output directory')
    upstream = json.loads((source/'manifest.json').read_text())
    for name, expected in upstream['hashes'].items():
        if hashlib.sha256((source/name).read_bytes()).hexdigest() != expected:
            raise ValueError('Weekly source checksum mismatch: '+name)
    dates = upstream['service_dates']
    if [d['service_date'] for d in upstream['daily_files']] != dates or {d['service_date'] for d in upstream['matching_schedules']} != set(dates):
        raise ValueError('Daily files and schedule coverage must match all seven service dates')
    parsed = [datetime.strptime(d,'%Y-%m-%d').date() for d in dates]
    if len(parsed) != 7 or any((b-a).days != 1 for a,b in zip(parsed,parsed[1:])):
        raise ValueError('Expected seven distinct consecutive service dates')
    routes, stops, trips, times, observations = {}, {}, [], [], []
    quarantine = []
    per_day = []
    schedules = {r['service_date']:r for r in upstream['matching_schedules']}
    for daily in upstream['daily_files']:
        day = daily['service_date']
        ymd = day.replace('-','')
        events = read_csv(source/daily['csv_file'])
        if len(events) != daily['rows'] or any(r['service_date'] != ymd for r in events):
            raise ValueError('Source row count or service date mismatch: '+day)
        captured = {r['trip_id'] for r in events}
        with zipfile.ZipFile(source/schedules[day]['file']) as archive:
            def rows(name):
                with archive.open(name) as f:
                    yield from csv.DictReader(io.TextIOWrapper(f,encoding='utf-8-sig',newline=''))
            weekday = parsed[dates.index(day)].strftime('%A').lower()
            active = set()
            if 'calendar.txt' in archive.namelist():
                active = {r['service_id'] for r in rows('calendar.txt')
                          if r['start_date'] <= ymd <= r['end_date'] and r[weekday] == '1'}
            if 'calendar_dates.txt' in archive.namelist():
                for r in rows('calendar_dates.txt'):
                    if r['date'] == ymd:
                        if r['exception_type'] == '1': active.add(r['service_id'])
                        else: active.discard(r['service_id'])
            matched = {r['trip_id']:r for r in rows('trips.txt')
                       if r['trip_id'] in captured and r['service_id'] in active}
            schedule = [r for r in rows('stop_times.txt') if r['trip_id'] in matched]
            if not schedule:
                raise ValueError('No exact active-schedule matches: '+day)
            needed_stops = {r['stop_id'] for r in schedule}
            needed_routes = {r['route_id'] for r in matched.values()}
            for r in rows('stops.txt'):
                if r['stop_id'] in needed_stops:
                    selected = {k:r[k] for k in ['stop_id','stop_name','stop_lat','stop_lon']}
                    if r['stop_id'] in stops and stops[r['stop_id']] != selected:
                        raise ValueError('Stop metadata changes across schedule versions: '+r['stop_id'])
                    stops[r['stop_id']] = selected
            for r in rows('routes.txt'):
                if r['route_id'] in needed_routes:
                    routes[r['route_id']] = {k:r.get(k,'') for k in ['route_id','route_short_name','route_long_name','route_type']}
        # Date-scope trip IDs so changed schedules and reused IDs never collide.
        for tid, r in matched.items():
            trips.append(dict(trip_id=day+':'+tid,route_id=r['route_id'],service_id=ymd,
                              direction_id=r.get('direction_id') or '0'))
        actuals = defaultdict(list)
        for r in events:
            if r['stop_timestamp']:
                actuals[(r['trip_id'],r['stop_id'])].append(int(r['stop_timestamp']))
        keys = set()
        for r in schedule:
            key = r['trip_id'],r['stop_id']
            if key in keys:
                raise ValueError('Looping trip-stop schedule requires a sequence-aware adapter: '+str(key))
            keys.add(key)
            times.append(dict(trip_id=day+':'+r['trip_id'],stop_id=r['stop_id'],
                              stop_sequence=r['stop_sequence'],arrival_time=r['arrival_time'],departure_time=r['departure_time']))
            epoch = min(actuals[key]) if actuals[key] else None
            actual = datetime.fromtimestamp(epoch,ZoneInfo(TIMEZONE)).replace(tzinfo=None).isoformat() if epoch is not None else ''
            observations.append(dict(service_date=day,trip_id=day+':'+r['trip_id'],stop_id=r['stop_id'],
                                     actual_arrival=actual,status='observed' if epoch is not None else 'unknown',provenance=KIND))
        unmatched = [r for r in events if (r['trip_id'],r['stop_id']) not in keys]
        quarantine.extend(dict(r,reason='No exact calendar-active GTFS trip/stop match') for r in unmatched)
        per_day.append(dict(service_date=day,captured_rows=len(events),captured_trips=len(captured),
                            matched_trips=len(matched),scheduled_calls=len(schedule),unmatched_source_rows=len(unmatched),
                            duplicate_trip_stop_rows=daily['duplicate_trip_stop_rows']))
    if set(stops) != {r['stop_id'] for r in times}:
        raise ValueError('Missing stop coordinates')
    root.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='week-import-',dir=root) as staging:
        raw = Path(staging)/'raw'
        for name, table in [('routes.txt',list(routes.values())),('stops.txt',list(stops.values())),
                            ('trips.txt',trips),('stop_times.txt',times),('observations.csv',observations)]:
            write_csv(raw/name,table)
        if quarantine: write_csv(raw/'source_quarantine.csv',quarantine)
        source_info = dict(source_directory='data/source/mbta_week',upstream=upstream,daily=per_day,
                           source_rows=upstream['total_stop_events'],matched_schedule_trips=len(trips),
                           unmatched_source_rows=len(quarantine),
                           export_hashes=upstream['hashes'],
                           method='Date-specific archived GTFS, active service calendar and exact trip/stop join. Earliest non-null agency stop_timestamp for duplicate trip/stop events; missing detections remain unknown. Trip IDs are prefixed with service date.')
        write_json(raw/'source_provenance.json',source_info)
        hashes = {p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(raw.iterdir())}
        write_json(raw/'manifest.json',dict(source_kind=KIND,source=upstream['source'],
                   provenance='MBTA historical weekly stop-event extract — 8–14 May 2023; selected exact schedule matches',
                   source_url=upstream['source_url'],licence=upstream['licence_url'],
                   attribution='Data provided by MassDOT / MBTA. Independent student application; no agency endorsement.',
                   source_limitation='Seven days of agency-processed subway stop events. stop_timestamp may use a trip-update fallback; duplicate events use the earliest timestamp. Added/unmatched trips are quarantined. No cancellation labels, passenger counts or validated predictive model.',
                   service_dates=dates,days=7,timezone=TIMEZONE,coordinate_system='WGS84 EPSG:4326',
                   cancellation_labels_available=False,expected_calls=len(observations),hashes=hashes))
        raw.rename(root/'raw')
    return source_info


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source',type=Path,default=SOURCE)
    parser.add_argument('--output',type=Path,default=DATA)
    args=parser.parse_args()
    print(json.dumps(import_week(args.source,args.output),default=str,indent=2))
