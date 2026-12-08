"""Optional online reacquisition of the pinned public MBTA archive.
Requires requirements-data.txt. Normal operation uses bundled CSV exports offline.
"""
import argparse
import csv
import hashlib
import io
import json
import sys
from pathlib import Path
from urllib.request import urlopen
ROOT=Path(__file__).resolve().parents[1]
FIELDS=['vehicle.current_status','vehicle.current_stop_sequence','vehicle.stop_id','vehicle.timestamp',
        'vehicle.trip.direction_id','vehicle.trip.route_id','vehicle.trip.start_date','vehicle.trip.start_time','vehicle.trip.trip_id']
RAIL={'Blue','Green-B','Green-C','Green-D','Green-E','Mattapan','Orange','Red'}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True,help='New export directory; existing directories are refused')
    args=parser.parse_args()
    if args.output.exists():raise FileExistsError('Choose a new output directory')
    import pyarrow as pa
    import pyarrow.compute as pc
    import pyarrow.parquet as pq
    manifest=json.loads((ROOT/'data/source/mbta/upstream_sources.json').read_text())
    tables={};states={}
    for item in manifest['files']:
        print('Downloading',item['path'],flush=True)
        with urlopen(item['url'],timeout=120) as response:payload=response.read()
        blob=hashlib.sha1(b'blob '+str(len(payload)).encode()+b'\0'+payload).hexdigest()
        if blob!=item['git_blob_sha']:raise ValueError('Upstream Git blob checksum mismatch')
        table=pq.read_table(io.BytesIO(payload))
        kind=item['path'].split('/')[3]
        if kind=='RT_VEHICLE_POSITIONS':
            table=table.select(FIELDS)
            table=table.filter(pc.and_(pc.is_in(table['vehicle.trip.route_id'],value_set=pa.array(sorted(RAIL))),pc.equal(table['vehicle.trip.start_date'],'20230508')))
            for row in table.to_pylist():
                row={k:'' if row[k] is None else str(row[k]) for k in FIELDS}
                states[tuple(row.values())]=row
        else:tables[kind]=table
    ids={r['vehicle.trip.trip_id'] for r in states.values()}
    trips=tables['TRIPS'].filter(pc.is_in(tables['TRIPS']['trip_id'],value_set=pa.array(sorted(ids))))
    times=tables['STOP_TIMES'].filter(pc.is_in(tables['STOP_TIMES']['trip_id'],value_set=trips['trip_id'].combine_chunks()))
    stops=tables['STOPS'].filter(pc.is_in(tables['STOPS']['stop_id'],value_set=pc.unique(times['stop_id'])))
    routes=tables['ROUTES'].filter(pc.is_in(tables['ROUTES']['route_id'],value_set=pa.array(sorted(RAIL))))
    args.output.mkdir(parents=True)
    def write(name,rows,fields=None):
        rows=list(rows)
        with (args.output/name).open('w',newline='') as f:
            writer=csv.DictWriter(f,fieldnames=fields or list(rows[0]))
            writer.writeheader();writer.writerows({k:'' if v is None else v for k,v in row.items()} for row in rows)
    write('vehicle_positions.csv',states.values(),FIELDS)
    for name,table in [('trips',trips),('stop_times',times),('stops',stops),('routes',routes),('calendar',tables['CALENDAR']),('calendar_dates',tables['CALENDAR_DATES'])]:
        write(name+'.csv',table.to_pylist())
    (args.output/'upstream_sources.json').write_text(json.dumps(manifest,indent=2))
    print('Reacquired exports:',args.output)
    print('Next: python -m mobility.import_mbta --source EXPORT_DIR --output NEW_DATA_DIR')


if __name__=='__main__':main()
