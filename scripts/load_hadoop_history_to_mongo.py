#!/usr/bin/env python3
"""Load historical vital signs from Hadoop (HDFS) into MongoDB.

This script is meant to be run with spark-submit on your Hadoop cluster.
It reads Parquet/CSV files from HDFS, normalizes the schema, and writes
into MongoDB collection `sensor_data_history` used by the Flask app.

Theoretical stack:
- Storage: Hadoop HDFS (historical files, cheap + scalable)
- Compute: Spark (distributed processing, schema inference, filtering)
- Serving: MongoDB (fast random access for the web app)
"""

import os
from pyspark.sql import SparkSession
from pyspark.sql.functions import col

HDFS_PATH = os.environ.get('HADOOP_HISTORY_PATH', 'hdfs:///data/hospital/vital_signs/')
MONGO_URI = os.environ.get('MONGO_URI', 'mongodb://localhost:27017/hospital.sensor_data_history')


def main():
    spark = (
        SparkSession.builder
        .appName('LoadHospitalHistoryToMongo')
        .config('spark.mongodb.output.uri', MONGO_URI)
        .getOrCreate()
    )

    print('=' * 70)
    print('📦 Loading historical data from HDFS to MongoDB')
    print(f'HDFS path: {HDFS_PATH}')
    print(f'Mongo URI: {MONGO_URI}')
    print('=' * 70)

    # Read Parquet or CSV depending on your storage format.
    # Parquet is preferred for schema + performance.
    if HDFS_PATH.endswith('.parquet') or HDFS_PATH.endswith('/'):
        df = spark.read.parquet(HDFS_PATH)
    else:
        df = spark.read.option('header', 'true').csv(HDFS_PATH)

    # Normalize expected columns
    needed_cols = ['patient_id', 'timestamp', 'heart_rate', 'spo2', 'temperature', 'device']
    for c in needed_cols:
        if c not in df.columns:
            df = df.withColumn(c, col(df.columns[0]) * 0 if False else col(df.columns[0]).cast('string'))

    df_norm = (
        df.select(
            col('patient_id').cast('int').alias('patient_id'),
            col('timestamp').cast('string').alias('timestamp'),
            col('heart_rate').cast('int').alias('heart_rate'),
            col('spo2').cast('int').alias('spo2'),
            col('temperature').cast('double').alias('temperature'),
            col('device').cast('string').alias('device'),
        )
    )

    print(f'Total rows read from HDFS: {df_norm.count()}')

    # Write to MongoDB (append mode)
    (
        df_norm.write
        .format('mongodb')
        .mode('append')
        .save()
    )

    print('✅ Historical data successfully written to MongoDB collection sensor_data_history')
    spark.stop()


if __name__ == '__main__':
    main()
