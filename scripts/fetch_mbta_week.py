"""Download a real Monday-to-Sunday MBTA subway dataset and matching GTFS feeds.

Keeps original daily Parquet files, a compact CSV export, and checksummed provenance.
Requires requirements-data.txt. Does not overwrite the existing dashboard dataset.
"""
import argparse
import csv
import hashlib
import io
import json
import re
import tempfile
import time
import zipfile
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from urllib.request import urlopen

BASE = 'https://performancedata.mbta.com/lamp/subway-on-time-performance-v1'
FEEDS = 'https://cdn.mbta.com/archive/archived_feeds.txt'
FIELDS = ['service_date', 'route_id', 'direction_id', 'trip_id', 'stop_id',
          'stop_sequence', 'start_time', 'stop_timestamp',
          'scheduled_arrival_time', 'scheduled_departure_time']


def download(url):
    for attempt in range(3):
        try:
            with urlopen(url, timeout=120) as response:
                payload = response.read(90 * 1024 * 1024 + 1)
            if len(payload) > 90 * 1024 * 1024:
                raise ValueError('Source file exceeds the 90 MiB download limit')
            return payload
        except OSError:
            if attempt == 2:
                raise
            time.sleep(2)


def choose_week(index, start=None):
    available = {date.fromisoformat(s) for s in re.findall(r'\b\d{4}-\d{2}-\d{2}\b', index)}
    if start:
        candidates = [date.fromisoformat(start)]
        if candidates[0].weekday() != 0:
            raise ValueError('Start date must be a Monday')
    else:
        # Prefer the earliest complete published week near the original May 2023 sample.
        candidates = sorted(d for d in available if d.weekday() == 0 and d >= date(2023, 5, 8))
    today = datetime.now(timezone.utc).date()
    for monday in candidates:
        days = [monday + timedelta(days=i) for i in range(7)]
        if all(d in available and d < today for d in days):
            return days
    raise ValueError('The published index does not contain the requested complete seven-day week')


def fetch_week(output, start=None):
    import pyarrow.parquet as pq
    output = Path(output)
    if output.exists():
        raise FileExistsError('Choose a new output directory; existing data is never overwritten')
    index = download(BASE + '/index.csv')
    days = choose_week(index.decode('utf-8-sig'), start)
    feed_index = download(FEEDS)
    feeds = list(csv.DictReader(io.StringIO(feed_index.decode('utf-8-sig'))))
    print('Selected real service dates:', ', '.join(map(str, days)), flush=True)
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='mbta-week-', dir=output.parent) as staging:
        root = Path(staging)
        (root / 'index.csv').write_bytes(index)
        (root / 'archived_feeds.txt').write_bytes(feed_index)
        records, schedule_records, fetched_feeds = [], [], {}
        for day in days:
            name = f'{day}-subway-on-time-performance-v1.parquet'
            url = f'{BASE}/{name}'
            print('Downloading', url, flush=True)
            payload = download(url)
            table = pq.read_table(io.BytesIO(payload))
            missing = set(FIELDS) - set(table.column_names)
            if missing:
                raise ValueError(f'{day}: missing columns {sorted(missing)}')
            rows = table.select(FIELDS).to_pylist()
            expected = int(day.strftime('%Y%m%d'))
            if not rows or any(int(r['service_date']) != expected for r in rows):
                raise ValueError(f'{day}: empty file or unexpected service date')
            keys = [(r['trip_id'], r['stop_id']) for r in rows]
            if len(keys) != len(set(keys)):
                raise ValueError(f'{day}: duplicate trip-stop identifiers')
            (root / name).write_bytes(payload)
            csv_name = f'{day}-stop-events.csv'
            with (root / csv_name).open('w', newline='') as f:
                writer = csv.DictWriter(f, fieldnames=FIELDS)
                writer.writeheader()
                writer.writerows({k: '' if v is None else v for k, v in r.items()} for r in rows)
            records.append(dict(service_date=str(day), file=name, csv_file=csv_name,
                                url=url, bytes=len(payload), sha256=hashlib.sha256(payload).hexdigest(),
                                rows=len(rows), trips=len({r['trip_id'] for r in rows}),
                                routes=sorted({r['route_id'] for r in rows}),
                                observed_stop_events=sum(r['stop_timestamp'] is not None for r in rows),
                                scheduled_stop_events=sum(r['scheduled_arrival_time'] is not None for r in rows)))
            applicable = [f for f in feeds if f['feed_start_date'].replace('-', '') <= str(expected)
                          <= f['feed_end_date'].replace('-', '')]
            if not applicable:
                raise ValueError(f'{day}: no archived GTFS feed covers this date')
            feed = max(applicable, key=lambda f: f['feed_start_date'])
            feed_url = feed['archive_url']
            if not feed_url.startswith('https://'):
                raise ValueError('Expected an HTTPS schedule archive URL')
            if feed_url not in fetched_feeds:
                print('Downloading matching GTFS', feed_url, flush=True)
                feed_payload = download(feed_url)
                feed_name = f'gtfs-{len(fetched_feeds) + 1}.zip'
                with zipfile.ZipFile(io.BytesIO(feed_payload)) as archive:
                    required = {'routes.txt', 'stops.txt', 'trips.txt', 'stop_times.txt'}
                    if not required <= set(archive.namelist()) or archive.testzip() is not None:
                        raise ValueError('Invalid or incomplete GTFS archive')
                (root / feed_name).write_bytes(feed_payload)
                fetched_feeds[feed_url] = dict(file=feed_name, url=feed_url, bytes=len(feed_payload),
                                              sha256=hashlib.sha256(feed_payload).hexdigest())
            schedule_records.append(dict(service_date=str(day), **fetched_feeds[feed_url],
                                         feed_start_date=feed['feed_start_date'], feed_end_date=feed['feed_end_date']))
            print(json.dumps(records[-1]), flush=True)
        manifest = dict(source='MassDOT / MBTA LAMP public subway performance data',
                        source_url='https://performancedata.mbta.com/',
                        dictionary_url='https://github.com/mbta/lamp/blob/main/Data_Dictionary.md',
                        licence_url='https://cdn.mbta.com/sites/default/files/2023-08/mbta-massdot-develop-license-agreement.pdf',
                        downloaded_at=datetime.now(timezone.utc).isoformat(), service_dates=list(map(str, days)),
                        days=7, total_stop_events=sum(r['rows'] for r in records), daily_files=records,
                        matching_schedules=schedule_records,
                        interpretation='Agency-processed stop events. stop_timestamp can be an observed vehicle-position stop time or a trip-update fallback. These files differ from the original raw vehicle-position sample. Missing events do not establish cancellations.',
                        integration_status='Downloaded and source-validated; existing dashboard inputs are unchanged.',
                        hashes={p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(root.iterdir())})
        (root / 'manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')
        root.rename(output)
    print('COMPLETE:', output, '—', manifest['total_stop_events'], 'real stop events across seven consecutive days', flush=True)
    return manifest


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--start', help='Optional Monday YYYY-MM-DD; default is earliest complete week since May 2023')
    args = parser.parse_args()
    fetch_week(args.output, args.start)
