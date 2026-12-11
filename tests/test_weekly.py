import csv
import hashlib
import io
import json
import zipfile
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import pytest

from mobility.import_week import import_week, KIND
from mobility.io import write_csv, write_json, read_csv
from mobility.pipeline import run
from mobility.server import select
from mobility.decision import scenario
from test_project import invoke


@pytest.fixture(scope='module')
def weekly(tmp_path_factory):
    base=tmp_path_factory.mktemp('weekly-fixture')
    source=base/'source';source.mkdir()
    dates=[f'2023-05-{d:02}' for d in range(8,15)]
    daily=[];schedules=[]
    for i,day in enumerate(dates):
        name=f'feed-{i}.zip'
        tables={
            'calendar.txt':[dict(service_id='ALL',start_date='20230501',end_date='20230531',**{d:'1' for d in ['monday','tuesday','wednesday','thursday','friday','saturday','sunday']})],
            'routes.txt':[dict(route_id='Blue',route_long_name='Blue Line',route_short_name='',route_type='1')],
            'stops.txt':[dict(stop_id=s,stop_name=s,stop_lat='42',stop_lon='-71') for s in ['A','B']],
            'trips.txt':[dict(trip_id=t,service_id='ALL',route_id='Blue',direction_id=str(j)) for j,t in enumerate(['T1','T2'])],
            'stop_times.txt':[dict(trip_id=t,stop_id=s,stop_sequence=str(k+1),arrival_time=f'{8+i:02}:{k*5:02}:00',departure_time=f'{8+i:02}:{k*5:02}:00') for t in ['T1','T2'] for k,s in enumerate(['A','B'])],
        }
        with zipfile.ZipFile(source/name,'w') as archive:
            for file,rows in tables.items():
                stream=io.StringIO();writer=csv.DictWriter(stream,fieldnames=list(rows[0]));writer.writeheader();writer.writerows(rows)
                archive.writestr(file,stream.getvalue())
        events=[]
        for t in ['T1','T2']:
            for k,s in enumerate(['A','B']):
                at=datetime.fromisoformat(day)+timedelta(hours=8+i,minutes=k*5)
                epoch=int(at.replace(tzinfo=ZoneInfo('America/New_York')).timestamp())
                events.append(dict(service_date=day.replace('-',''),route_id='Blue',trip_id=t,stop_id=s,stop_timestamp=str(epoch) if (t,s)!=('T2','B') else ''))
        events.append(dict(events[0],stop_timestamp=str(int(events[0]['stop_timestamp'])+60)))
        events.append(dict(events[0],trip_id='ADDED'))
        csv_name=f'{day}.csv';write_csv(source/csv_name,events)
        daily.append(dict(service_date=day,csv_file=csv_name,rows=len(events),duplicate_trip_stop_rows=1))
        schedules.append(dict(service_date=day,file=name))
    write_json(source/'manifest.json',dict(service_dates=dates,daily_files=daily,matching_schedules=schedules,
               source='MBTA fixture',source_url='https://performancedata.mbta.com/',
               licence_url='https://cdn.mbta.com/licence.pdf',total_stop_events=42,
               hashes={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in source.iterdir()}))
    root=base/'data';info=import_week(source,root)
    snapshot=run(root,artifacts=base/'artifacts')
    return root,snapshot,info,source


def test_weekly_date_scoped_schedule_and_earliest_duplicate(weekly):
    root,s,info,_=weekly
    assert s['summary']['scheduled_trips']==14
    assert s['quality']['accepted_rows']==28
    assert s['summary']['observed_calls']==21
    assert s['summary']['on_time_pct']==100
    assert s['summary']['median_delay_seconds']==0
    assert s['summary']['missed_trip_pct'] is None
    assert s['quality']['unmatched_source_rows']==7
    assert len({r['trip_id'] for r in s['calls']})==14
    assert len({r['scheduled_seconds'] for r in s['calls'] if r['stop_id']=='A'})==7
    assert all(r['provenance']==KIND for r in s['calls'])
    assert all(r['actual_headway_seconds'] is None for r in s['calls'])
    assert len(info['daily'])==7


def test_weekly_only_available_dates_and_zero_values(weekly):
    root,s,_,_=weekly
    code,body=invoke('/api/dashboard?start=2023-05-08&end=2023-05-08&direction=1',root)
    data=json.loads(body)
    assert code==200 and len(data['available_dates'])==7
    assert data['summary']['scheduled_trips']==1
    assert data['summary']['median_delay_seconds']==0
    assert data['summary']['on_time_pct']==100
    assert data['summary']['unknown_call_pct']==50
    code,body=invoke('/api/dashboard?hour_min=0&hour_max=0',root)
    empty=json.loads(body)
    assert code==200 and empty['summary']['scheduled_trips']==0
    assert empty['summary']['on_time_pct'] is None and not empty['rankings']
    code,body=invoke('/api/export?hour_min=0&hour_max=0',root)
    assert code==200 and len(body.decode().splitlines())==1


@pytest.mark.parametrize('query',[
    'start=2023-05-07','end=2023-05-15','start=2023-05-09&end=2023-05-08',
    'start=2023-02-30','start=bad','hour_min=-1','hour_max=48',
    'hour_min=2&hour_max=1','hour_min=nan','hour_min=1.5','direction=2','route=unknown',
    'start=2023-05-08&start=2023-05-09',
])
def test_reject_bad_dashboard_and_export_filters(weekly,query):
    for endpoint in ['dashboard','export']:
        code,body=invoke('/api/'+endpoint+'?'+query,weekly[0])
        assert code==400 and json.loads(body)['error']


@pytest.mark.parametrize('query',[
    'headway=0','headway=nan','headway=inf','headway=61','baseline=1','cycle=9',
    'cycle=181','fleet=0','fleet=51','fleet=1.5','fleet=','cv=nan','cv=inf','cv=-1','cv=3.1',
])
def test_reject_bad_scenario_numbers(weekly,query):
    assert invoke('/api/scenario?'+query,weekly[0])[0]==400


def test_weekly_source_integrity_and_no_overwrite(weekly,tmp_path):
    root,_,_,source=weekly
    with pytest.raises(FileExistsError):import_week(source,root)
    original=(source/'manifest.json').read_text()
    manifest=json.loads(original);manifest['hashes']['2023-05-08.csv']='0'*64
    (source/'manifest.json').write_text(json.dumps(manifest))
    try:
        with pytest.raises(ValueError,match='checksum'):import_week(source,tmp_path/'bad')
        assert not (tmp_path/'bad/raw').exists()
    finally:(source/'manifest.json').write_text(original)


def test_default_weekly_source_if_bundled():
    from mobility.config import DATA, ROOT
    if not (DATA/'raw/manifest.json').exists():pytest.skip('Full weekly data is exercised in CI')
    from mobility.validate import validate
    rows,rejected,routes,stops=validate(DATA/'raw')
    assert sorted({r['service_date'] for r in rows})==[f'2023-05-{i:02}' for i in range(8,15)]
    provenance=json.loads((DATA/'raw/source_provenance.json').read_text())
    assert len(routes)==8
    assert len(rows)==sum(d['scheduled_calls'] for d in provenance['daily'])
    assert len(rows)==189859
    assert all(r['delay_seconds'] is None for r in rows if r['status']=='unknown')
    assert len(rejected)==108
    assert len({r['trip_id'] for r in rows})==10556
    assert sum(r['status']=='observed' for r in rows)==163348
    assert len(stops)==265
    source=ROOT/'data/source/mbta_week'
    actuals={}
    for day in json.loads((source/'manifest.json').read_text())['daily_files']:
        for event in read_csv(source/day['csv_file']):
            if event['stop_timestamp']:
                key=(day['service_date']+':'+event['trip_id'],event['stop_id'])
                epoch=int(event['stop_timestamp'])
                actuals[key]=min(epoch,actuals.get(key,epoch))
    for row in rows:
        if row['status']=='observed':
            expected=datetime.fromtimestamp(actuals[(row['trip_id'],row['stop_id'])],ZoneInfo('America/New_York')).replace(tzinfo=None).isoformat()
            assert row['actual_arrival']==expected
