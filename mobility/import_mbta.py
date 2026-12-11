"""Normalize a pinned MBTA LAMP historical extract; never generate actual arrivals."""
import argparse
import hashlib
from collections import defaultdict
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo
from .config import DATA, ROOT
from .io import read_csv, write_csv, write_json

COMMIT = '88a4ad2bf79b23b1f951eb9921f91edd16937758'
REPOSITORY = 'https://github.com/mbta/lamp'
TIMEZONE = 'America/New_York'
LICENCE = 'https://cdn.mbta.com/sites/default/files/2023-08/mbta-massdot-develop-license-agreement.pdf'



def import_sample(source=ROOT/'data'/'source'/'mbta', root=DATA):
    raw = root/'raw'
    if (raw/'manifest.json').exists():
        raise FileExistsError('Raw data already exists; choose a new output directory.')
    import json
    upstream=json.loads((source/'upstream_sources.json').read_text())
    vp = read_csv(source/'vehicle_positions.csv')
    sampled_ids = {r['vehicle.trip.trip_id'] for r in vp}
    calendar=read_csv(source/'calendar.csv')
    exceptions=read_csv(source/'calendar_dates.csv')
    source_dates=sorted({r['vehicle.trip.start_date'] for r in vp})
    if len(source_dates)!=1:
        raise ValueError('This archive adapter expects one service date')
    service_date=source_dates[0]
    weekday=datetime.strptime(service_date,'%Y%m%d').strftime('%A').lower()
    active={r['service_id'] for r in calendar if r['start_date']<=service_date<=r['end_date'] and r[weekday]=='1'}
    for row in exceptions:
        if row['date']==service_date:
            if row['exception_type']=='1':active.add(row['service_id'])
            else:active.discard(row['service_id'])
    trips = [r for r in read_csv(source/'trips.csv') if r['trip_id'] in sampled_ids and r['service_id'] in active]
    trip_ids = {r['trip_id'] for r in trips}
    times = [r for r in read_csv(source/'stop_times.csv') if r['trip_id'] in trip_ids]
    stop_ids = {r['stop_id'] for r in times}
    route_ids = {r['route_id'] for r in trips}
    stops = [r for r in read_csv(source/'stops.csv') if r['stop_id'] in stop_ids]
    routes = [r for r in read_csv(source/'routes.csv') if r['route_id'] in route_ids]
    if {r['stop_id'] for r in stops} != stop_ids:
        raise ValueError('Source export is missing scheduled stop metadata')
    actuals = {}
    dates = set()
    for row in vp:
        day = datetime.strptime(row['vehicle.trip.start_date'], '%Y%m%d').date().isoformat()
        dates.add(day)
        # STOPPED_AT is an AVL stop-detection proxy, not a prediction of a future arrival.
        if row['vehicle.current_status'] != 'STOPPED_AT':
            continue
        key = (day, row['vehicle.trip.trip_id'], row['vehicle.stop_id'])
        epoch = int(row['vehicle.timestamp'])
        actuals[key] = min(epoch,actuals.get(key,epoch))
    observations, scope_keys = [], set()
    def observation(key):
        epoch = actuals.get(key)
        actual = datetime.fromtimestamp(epoch,ZoneInfo(TIMEZONE)).replace(tzinfo=None).isoformat() if epoch is not None else ''
        return dict(service_date=key[0],trip_id=key[1],stop_id=key[2],actual_arrival=actual,
                    status='observed' if epoch is not None else 'unknown',provenance='mbta_lamp_historical_extract')
    # Grid limited to selected matching trips; this is not the complete agency timetable.
    for day in sorted(dates):
        for row in times:
            key = (day,row['trip_id'],row['stop_id'])
            scope_keys.add(key)
            observations.append(observation(key))
    unmatched = sorted(set(actuals)-scope_keys)
    observations.extend(observation(key) for key in unmatched)
    for name,rows in [('routes',routes),('stops',stops),('trips',trips),('stop_times',times)]:
        write_csv(raw/f'{name}.txt',rows)
    write_csv(raw/'observations.csv',observations)
    service_ids={r['service_id'] for r in trips}
    write_csv(raw/'calendar.txt',[r for r in calendar if r['service_id'] in service_ids])
    selected_exceptions=[r for r in exceptions if r['service_id'] in service_ids]
    if selected_exceptions:write_csv(raw/'calendar_dates.txt',selected_exceptions)
    source_info = dict(repository=REPOSITORY,commit=COMMIT,upstream=upstream,
                       export_hashes={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(source.glob('*.csv'))},
                       captured_vehicle_rows=len(vp),captured_trip_ids=len(sampled_ids),matched_schedule_trips=len(trips),
                       unmatched_stop_events=len(unmatched),method='Earliest STOPPED_AT timestamp per service_date/trip_id/stop_id; exact archived GTFS and active-calendar join; unknown for absent stop detections.')
    write_json(raw/'source_provenance.json',source_info)
    hashes={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(raw.iterdir()) if p.is_file()}
    write_json(raw/'manifest.json',dict(source_kind='mbta_lamp_historical_extract',
               source='MassDOT / MBTA LAMP agency-published historical GTFS-RT archive sample',
               provenance='MBTA historical extract — selected trips, 8 May 2023; not network-wide service metrics',
               source_url=REPOSITORY,source_commit=COMMIT,licence=LICENCE,
               attribution='Data provided by MassDOT / MBTA. Independent student application; no agency endorsement or affiliation.',
               source_limitation='Two hourly GTFS-RT archive partitions published in the agency repository test files. Selection, capture-window censoring and schedule-version mismatches limit representativeness; not a network performance survey.',
               service_dates=sorted(dates),days=len(dates),timezone=TIMEZONE,
               coordinate_system='WGS84 EPSG:4326',cancellation_labels_available=False,
               expected_calls=len(scope_keys),hashes=hashes))
    return source_info


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source',type=Path,default=ROOT/'data'/'source'/'mbta')
    parser.add_argument('--output',type=Path,default=DATA)
    args=parser.parse_args()
    print(import_sample(args.source,args.output))


if __name__=='__main__':main()
