"""Read-only local dashboard server. Bind only to localhost; no credentials needed."""
import argparse
import csv
import io
import json
from datetime import date
from functools import lru_cache
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs
from pathlib import Path
from .config import ROOT, DATA
from .analytics import metrics, aggregate, hotspots
from .decision import compare


def select(snapshot, query):
    routes = query.get('route', [])
    dates = sorted({r['service_date'] for r in snapshot['calls']})
    start = query.get('start', [dates[0]])[0]
    end = query.get('end', [dates[-1]])[0]
    for value in (start,end):
        if date.fromisoformat(value).isoformat() != value or value not in dates:
            raise ValueError('Choose a service date with available data')
    if any(r not in {r['route_id'] for r in snapshot['routes']} for r in routes):
        raise ValueError('Unknown route')
    if any(len(values) != 1 for key,values in query.items() if key != 'route'):
        raise ValueError('Use one value per filter')
    low = int(query.get('hour_min', ['0'])[0])
    high = int(query.get('hour_max', ['47'])[0])
    if not 0 <= low <= high <= 47 or start > end:
        raise ValueError('Invalid time range')
    direction = query.get('direction', [])
    if direction and direction[0] not in ('0','1'):
        raise ValueError('Invalid direction')
    return [r for r in snapshot['calls'] if (not routes or r['route_id'] in routes)
            and (not direction or str(r.get('direction_id',0))==direction[0])
            and start <= r['service_date'] <= end and low <= r['hour'] <= high]


@lru_cache(maxsize=2)
def read_snapshot(path, modified_ns, size):
    return json.loads(Path(path).read_text())


@lru_cache(maxsize=32)
def dashboard(path, modified_ns, size, filters):
    snapshot = read_snapshot(path,modified_ns,size)
    rows = select(snapshot,dict(filters))
    dates = sorted({r['service_date'] for r in snapshot['calls']})
    return dict(provenance=snapshot['provenance'],metadata=snapshot.get('metadata',{}),
                generated_at=snapshot['generated_at'],engine=snapshot['engine'],quality=snapshot['quality'],
                summary=metrics(rows),rankings=aggregate(rows,('route_id',)),hotspots=hotspots(rows),
                timeline=aggregate(rows,('service_date',)),hourly=aggregate(rows,('hour',)),routes=snapshot['routes'],
                date_min=dates[0],date_max=dates[-1],available_dates=dates,
                hour_max=max(23,max(r['hour'] for r in snapshot['calls'])))


class Handler(BaseHTTPRequestHandler):
    data_dir = DATA

    def send(self, body, content_type='application/json', status=200, download=False):
        if isinstance(body, (dict,list)):
            body = json.dumps(body, allow_nan=False)
        body = body.encode() if isinstance(body,str) else body
        self.send_response(status)
        self.send_header('Content-Type', content_type)
        self.send_header('Content-Length',str(len(body)))
        self.send_header('Cache-Control','no-store')
        self.send_header('X-Content-Type-Options','nosniff')
        if download:
            self.send_header('Content-Disposition','attachment; filename="transitscope-routes.csv"')
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        parsed = urlparse(self.path)
        query = parse_qs(parsed.query,keep_blank_values=True)
        try:
            if parsed.path in ('/','/app.js','/style.css'):
                name = {'/':'index.html','/app.js':'app.js','/style.css':'style.css'}[parsed.path]
                kind = {'index.html':'text/html; charset=utf-8','app.js':'text/javascript','style.css':'text/css'}[name]
                return self.send((ROOT/'web'/name).read_bytes(),kind)
            if parsed.path == '/api/scenario':
                return self.send(compare(float(query.get('headway',['15'])[0]),float(query.get('cycle',['60'])[0]),
                                         int(query.get('fleet',['4'])[0]),float(query.get('cv',['0.2'])[0]),float(query.get('baseline',['20'])[0])))
            if parsed.path not in ('/api/dashboard','/api/export','/api/health'):
                return self.send({'error':'Not found'},status=404)
            path = self.data_dir/'curated'/'snapshot.json'
            if not path.exists():
                return self.send({'error':'Run python3 -m mobility.pipeline first.'},status=503)
            stat = path.stat()
            snapshot = read_snapshot(str(path),stat.st_mtime_ns,stat.st_size)
            if parsed.path == '/api/health':
                return self.send(dict(status='ready',engine=snapshot['engine'],generated_at=snapshot['generated_at']))
            data = dashboard(str(path),stat.st_mtime_ns,stat.st_size,tuple(sorted((k,tuple(v)) for k,v in query.items())))
            if parsed.path == '/api/export':
                stream = io.StringIO()
                fields = ['provenance','route_id'] + list(metrics([]))
                writer = csv.DictWriter(stream, fieldnames=fields)
                writer.writeheader()
                writer.writerows(dict(provenance=snapshot['provenance'],**r) for r in data['rankings'])
                return self.send(stream.getvalue(),'text/csv; charset=utf-8',download=True)
            return self.send(data)
        except (ValueError,TypeError) as exc:
            self.send({'error':str(exc)},status=400)
        except Exception:
            import logging
            logging.exception('Dashboard request failed')
            self.send({'error':'Unable to load snapshot. Check server logs and rerun pipeline.'},status=500)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--port',type=int,default=8501)
    parser.add_argument('--data-dir',type=Path,default=DATA)
    args = parser.parse_args()
    Handler.data_dir=args.data_dir
    print(f'TransitScope: http://127.0.0.1:{args.port}',flush=True)
    ThreadingHTTPServer(('127.0.0.1',args.port),Handler).serve_forever()


if __name__ == '__main__':
    main()
