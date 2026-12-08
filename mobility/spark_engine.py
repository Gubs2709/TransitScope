"""Required substantive Spark path: typed ingestion, join, windows and SQL KPIs.
No silent fallback if Spark is selected. Java 11/17 and PySpark 3.5 required.
"""
from pathlib import Path


def run_spark(clean_path, output, timezone='Asia/Kolkata'):
    output.mkdir(parents=True, exist_ok=True)
    from pyspark.sql import SparkSession, functions as F, Window
    from pyspark.sql.types import StructType, StructField, StringType, IntegerType, DoubleType
    string_cols = {'service_date','trip_id','stop_id','actual_arrival','status','provenance','route_id','scheduled_arrival','stop_name','cancellation_labels_available','quality_flag'}
    int_cols = {'stop_sequence','scheduled_seconds','hour','direction_id','source_stop_sequence','expected_stop_count'}
    import csv
    with Path(clean_path).open() as f:
        columns = next(csv.reader(f))
    schema = StructType([StructField(c, StringType() if c in string_cols else IntegerType() if c in int_cols else DoubleType(), True) for c in columns])
    spark = (SparkSession.builder.master('local[2]').appName('TransitScope')
             .config('spark.sql.session.timeZone',timezone)
             .config('spark.sql.shuffle.partitions','4').config('spark.ui.enabled','false').getOrCreate())
    try:
        df = spark.read.option('header',True).schema(schema).csv(str(clean_path))
        origins = df.filter((F.col('stop_sequence') == 1) & (F.col('status') == 'observed'))
        window = Window.partitionBy('route_id','direction_id','stop_id','service_date').orderBy('actual_arrival')
        origins = origins.withColumn('actual_epoch', F.unix_timestamp('actual_arrival', "yyyy-MM-dd'T'HH:mm:ss"))
        hw = origins.withColumn('hw', F.col('actual_epoch')-F.lag('actual_epoch').over(window)).select('service_date','trip_id','stop_id','hw')
        joined = df.join(hw, ['service_date','trip_id','stop_id'], 'left')
        joined.createOrReplaceTempView('calls')
        result = spark.sql('''SELECT route_id, hour,
          sum(CASE WHEN stop_sequence=1 THEN 1 ELSE 0 END) scheduled_trips,
          count(delay_seconds) observed_calls,
          CAST(100 AS DOUBLE)*sum(CASE WHEN delay_seconds BETWEEN -60 AND 300 THEN 1 ELSE 0 END)/count(delay_seconds) on_time_pct,
          percentile(delay_seconds,0.5) median_delay_seconds,
          percentile(delay_seconds,0.9) p90_delay_seconds,
          stddev_pop(hw)/avg(hw) headway_cv,
          CASE WHEN min(lower(cancellation_labels_available))='false' THEN NULL ELSE CAST(100 AS DOUBLE)*sum(CASE WHEN stop_sequence=1 AND status='cancelled' THEN 1 ELSE 0 END)/sum(CASE WHEN stop_sequence=1 THEN 1 ELSE 0 END) END missed_trip_pct
          FROM calls GROUP BY route_id,hour ORDER BY route_id,hour''')
        plan = result._jdf.queryExecution().toString()
        Path(output/'spark_plan.txt').write_text(plan)
        joined.drop('actual_headway_seconds').withColumnRenamed('hw','actual_headway_seconds').write.mode('overwrite').partitionBy('route_id').parquet(str(output/'calls.parquet'))
        return [r.asDict() for r in result.collect()]
    finally:
        spark.stop()
