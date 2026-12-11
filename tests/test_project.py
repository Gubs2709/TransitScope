import io
import json
from pathlib import Path
import pytest
from mobility.generate import generate
from mobility.validate import validate, seconds
from mobility.analytics import add_headways, metrics, quantile
from mobility.decision import compare, scenario
from mobility.pipeline import run
from mobility.server import Handler, select


@pytest.fixture(scope='module')
def dataset(tmp_path_factory):
    root = tmp_path_factory.mktemp('transit')
    generate(root, days=3)
    snapshot = run(root, artifacts=root/'evidence')
    return root, snapshot


def test_gtfs_after_midnight():
    assert seconds('25:15:00') == 90900
    with pytest.raises(ValueError): seconds('12:70:00')


def test_determinism_and_raw_preservation(dataset, tmp_path):
    root, _ = dataset
    generate(tmp_path, days=3)
    assert (tmp_path/'raw'/'manifest.json').read_bytes() == (root/'raw'/'manifest.json').read_bytes()
    with pytest.raises(FileExistsError): generate(root)


def test_quality_grid(dataset):
    _, s = dataset
    assert s['quality']['accepted_rows'] == 3*4*48*6
    assert s['quality']['quarantined_rows'] == 2
    assert s['quality']['reasons'] == ['duplicate','unknown trip/stop']
    assert all(r['delay_seconds'] is None for r in s['calls'] if r['status'] != 'observed')


def test_checksum_failure_retains_snapshot(dataset):
    root, _ = dataset
    before = (root/'curated'/'snapshot.json').read_bytes()
    path = root/'raw'/'routes.txt'
    content = path.read_bytes()
    try:
        path.write_bytes(content+b'corrupt')
        with pytest.raises(ValueError, match='checksum'): run(root,artifacts=root/'evidence')
        assert (root/'curated'/'snapshot.json').read_bytes() == before
    finally:
        path.write_bytes(content)


def test_known_metrics():
    calls = []
    for i,d in enumerate([-61,-60,0,300,301,None]):
        calls.append(dict(service_date='2026-01-01',trip_id=str(i),stop_id='A',stop_sequence=1,
                          route_id='R1',status='cancelled' if d is None else 'observed',delay_seconds=d,
                          actual_headway_seconds=1200 if i else None))
    m = metrics(calls)
    assert m['on_time_pct'] == 60
    assert m['median_delay_seconds'] == 0
    assert m['missed_trip_pct'] == pytest.approx(100/6)
    assert quantile([0,10], .9) == 9
    assert metrics([])['on_time_pct'] is None


def test_headways_do_not_cross_days(dataset):
    rows = dataset[1]['calls']
    valid_origins = [r for r in rows if r['stop_sequence']==1 and r['status']=='observed']
    assert sum(r['actual_headway_seconds'] is None for r in valid_origins) == 3*4
    assert all(r['actual_headway_seconds'] is None for r in rows if r['stop_sequence'] != 1)


def test_scenario_feasibility_and_baseline():
    c = compare(15,60,3,0)
    assert c['baseline']['expected_wait_minutes'] == 10
    assert c['proposed']['expected_wait_minutes'] == 7.5
    assert not c['proposed']['feasible']
    assert scenario(15,60,4,0)['feasible']
    with pytest.raises(ValueError): scenario(0,60,4,0)


def test_filters_and_empty_state(dataset):
    s = dataset[1]
    filtered = select(s, {'route':['R2'], 'hour_min':['8'], 'hour_max':['9']})
    assert filtered and all(r['route_id']=='R2' and 8<=r['hour']<=9 for r in filtered)
    with pytest.raises(ValueError): select(s, {'start':['2030-01-01']})
    with pytest.raises(ValueError): select(s, {'hour_min':['12'],'hour_max':['3']})


def invoke(path, root):
    # Real handler execution through an in-memory HTTP transport; works without socket permission.
    handler = Handler.__new__(Handler)
    handler.path = path
    handler.data_dir = root
    handler.wfile = io.BytesIO()
    handler.send_response = lambda code: setattr(handler,'code',code)
    handler.send_header = lambda *a: None
    handler.end_headers = lambda: None
    handler.do_GET()
    return handler.code, handler.wfile.getvalue()


def test_pipeline_to_ui_and_export(dataset):
    root, s = dataset
    code, body = invoke('/api/dashboard?route=R1',root)
    data = json.loads(body)
    assert code == 200 and data['summary']['scheduled_trips']==3*48
    assert len(data['rankings'])==1 and data['rankings'][0]['route_id']=='R1'
    code, body = invoke('/api/export?route=R1',root)
    import csv
    exported=list(csv.DictReader(io.StringIO(body.decode())))
    assert code==200 and exported[0]['route_id']=='R1'
    assert exported[0]['provenance']==s['provenance']
    assert invoke('/api/scenario?headway=15&fleet=4',root)[0]==200
    assert invoke('/api/scenario?headway=0',root)[0]==400
    assert invoke('/../../etc/passwd',root)[0]==404
    assert invoke('/api/health',root)[0]==200
    assert invoke('/',root)[0]==200


def test_spark_parity(dataset):
    pytest.importorskip('pyspark', reason='Install requirements.txt to verify mandatory Spark path')
    root, s = dataset
    actual = run(root, engine='spark', artifacts=root/'spark-evidence')
    assert actual['summary'] == s['summary']
    assert (root/'curated'/'calls.parquet').exists()
    assert (root/'curated'/'spark_plan.txt').exists()


@pytest.fixture(scope='module')
def real_dataset(tmp_path_factory):
    from mobility.import_mbta import import_sample
    root=tmp_path_factory.mktemp('mbta')
    info=import_sample(root=root)
    snapshot=run(root,artifacts=root/'evidence')
    return root,snapshot,info


def test_real_source_exact_join_and_calendar(real_dataset):
    root,s,info=real_dataset
    assert info['upstream']['archive_rows']==326267
    assert info['captured_vehicle_rows']==30529
    assert info['captured_trip_ids']==393
    assert info['matched_schedule_trips']==253
    assert s['summary']['scheduled_trips']==253
    assert s['quality']['accepted_rows']==4703
    assert s['quality']['reason_counts']=={'implausible delay':7,'unknown trip/stop':1214}
    assert s['summary']['missed_trip_pct'] is None
    assert s['summary']['observed_calls']==2927
    assert s['metadata']['timezone']=='America/New_York'
    assert len(s['routes'])==7


def test_actual_timestamps_trace_to_original_source(real_dataset):
    from mobility.config import ROOT
    from mobility.io import read_csv
    from datetime import datetime
    from zoneinfo import ZoneInfo
    events={}
    for row in read_csv(ROOT/'data/source/mbta/vehicle_positions.csv'):
        if row['vehicle.current_status']=='STOPPED_AT':
            key=(row['vehicle.trip.trip_id'],row['vehicle.stop_id'])
            epoch=int(row['vehicle.timestamp'])
            events[key]=min(epoch,events.get(key,epoch))
    for row in real_dataset[1]['calls']:
        if row['status']=='observed':
            expected=datetime.fromtimestamp(events[(row['trip_id'],row['stop_id'])],ZoneInfo('America/New_York')).replace(tzinfo=None).isoformat()
            assert row['actual_arrival']==expected


def test_real_directions_and_variable_stop_counts(real_dataset):
    s=real_dataset[1]
    assert len({r['expected_stop_count'] for r in s['calls']})>1
    origins=[r for r in s['calls'] if r['stop_sequence']==1]
    for r in origins:
        if r['actual_headway_seconds'] is not None:
            peers=[x for x in origins if x['status']=='observed' and x['route_id']==r['route_id']
                   and x['direction_id']==r['direction_id'] and x['stop_id']==r['stop_id'] and x['actual_arrival']<r['actual_arrival']]
            assert peers
    selected=select(s,{'route':['Blue'],'direction':['1']})
    assert selected and all(r['route_id']=='Blue' and r['direction_id']==1 for r in selected)
    assert metrics(selected)['scheduled_trips']<51


def test_real_quality_retains_invalid_scheduled_calls(real_dataset):
    s=real_dataset[1]
    repaired=[r for r in s['calls'] if r['quality_flag']=='invalid_actual_timestamp']
    assert len(repaired)==7
    assert all(r['status']=='unknown' and r['delay_seconds'] is None and not r['actual_arrival'] for r in repaired)
    assert s['quality']['raw_rows']==5917


def test_real_export_provenance_and_unavailable_labels(real_dataset):
    import csv
    root,s,_=real_dataset
    code,body=invoke('/api/export?route=Blue&direction=1',root)
    rows=list(csv.DictReader(io.StringIO(body.decode())))
    assert code==200 and len(rows)==1
    assert 'MBTA' in rows[0]['provenance'] and 'SYNTHETIC' not in rows[0]['provenance']
    assert rows[0]['missed_trip_pct']==''
    data=json.loads(invoke('/api/dashboard?route=Blue',root)[1])
    assert data['summary']['scheduled_trips']==51
    assert invoke('/api/dashboard?direction=8',root)[0]==400


def test_editable_baseline():
    result=compare(10,60,6,0,baseline_headway=15)
    assert result['baseline']['expected_wait_minutes']==7.5
    assert result['proposed']['expected_wait_minutes']==5


def test_real_spark_parity(real_dataset):
    pytest.importorskip('pyspark',reason='Install requirements.txt and use a socket-enabled runtime')
    root,s,_=real_dataset
    actual=run(root,engine='spark',artifacts=root/'spark-evidence')
    assert actual['summary']==s['summary']


def test_bundled_raw_integrity():
    from mobility.config import ROOT
    rows,rejected,routes,stops=validate(ROOT/'data/raw')
    assert len(rows)==4703
    assert len(rejected)==1221
