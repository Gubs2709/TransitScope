"""CLI orchestration. Publish one snapshot only after every stage succeeds."""
import argparse
import json
import logging
import time
from datetime import datetime, timezone
from pathlib import Path
from .config import DATA, ARTIFACTS
from .generate import generate
from .validate import validate
from .analytics import add_headways, aggregate, metrics, hotspots
from .io import write_csv, write_json


def run(root=DATA, engine='python', artifacts=ARTIFACTS):
    start = time.perf_counter()
    artifacts.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(level=logging.INFO, format='%(asctime)s %(levelname)s %(message)s',
                        handlers=[logging.FileHandler(artifacts/'pipeline.log'), logging.StreamHandler()], force=True)
    logging.getLogger('py4j').setLevel(logging.WARNING)
    try:
        if not (root/'raw'/'manifest.json').exists() and root.resolve() == DATA.resolve():
            from .import_week import import_week
            import_week(root=root)
        logging.info('Validating immutable raw input')
        manifest = json.loads((root/'raw'/'manifest.json').read_text())
        rows, rejected, routes, stops = validate(root/'raw')
        rows = add_headways(rows)
        write_csv(root/'cleaned'/'calls.csv', rows)
        if rejected:
            write_csv(root/'cleaned'/'quarantine.csv', rejected)
        reference = aggregate(rows)
        if engine == 'spark':
            from .spark_engine import run_spark
            logging.info('Executing Spark joins, windows, SQL aggregation and Parquet write')
            actual = run_spark(root/'cleaned'/'calls.csv', root/'curated', manifest.get('timezone','Asia/Kolkata'))
            for a,b in zip(reference, actual):
                for key in b:
                    if b[key] is None:
                        assert a[key] is None, (key,a[key],b[key])
                    elif isinstance(b[key], float):
                        assert abs(a[key]-b[key]) < 1e-7, (key,a[key],b[key])
                    else:
                        assert a[key] == b[key], key
            assert len(actual) == len(reference)
            write_json(artifacts/'spark_metrics.json', actual)
        summary = metrics(rows)
        from .io import read_csv
        quality = dict(raw_rows=len(read_csv(root/'raw'/'observations.csv')), repaired_unknown_calls=sum(r['quality_flag']!='valid' for r in rows), accepted_rows=len(rows), quarantined_rows=len(rejected),
                       reasons=sorted({r['reason'] for r in rejected}),
                       reason_counts={reason:sum(r['reason']==reason for r in rejected) for reason in sorted({r['reason'] for r in rejected})})
        if (root/'raw'/'source_quarantine.csv').exists():
            quality['unmatched_source_rows'] = len(read_csv(root/'raw'/'source_quarantine.csv'))
        snapshot = dict(schema_version=1, generated_at=datetime.now(timezone.utc).isoformat(), engine=engine,
                        provenance=manifest.get('provenance','SYNTHETIC DEMONSTRATION — no official city statistics'), metadata=manifest,
                        summary=summary, quality=quality, routes=routes, stops=stops, route_hour=reference,
                        hotspots=hotspots(rows), calls=rows)
        write_csv(root/'curated'/'route_hour.csv', reference)
        write_json(root/'curated'/'snapshot.json', snapshot)
        evidence = dict(engine=engine, elapsed_seconds=round(time.perf_counter()-start,3), quality=quality, summary=summary,
                        generated_at=snapshot['generated_at'], source=manifest['source'], spark_verified=engine=='spark')
        write_json(artifacts/'run_evidence.json', evidence)
        logging.info('Published %s calls; %s quarantined; engine=%s',len(rows),len(rejected),engine)
        return snapshot
    except Exception:
        logging.exception('Pipeline failed; previous UI snapshot retained')
        raise


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--engine', choices=['python','spark'], default='python')
    parser.add_argument('--generate', action='store_true')
    parser.add_argument('--data-dir', type=Path, default=DATA)
    args = parser.parse_args()
    if args.generate:
        generate(args.data_dir)
    run(args.data_dir,args.engine,artifacts=ARTIFACTS if args.data_dir.resolve()==DATA.resolve() else args.data_dir/'artifacts')


if __name__ == '__main__':
    main()
