import json
import os
import time
from datetime import datetime

import boto3
import pandas as pd
from dotenv import load_dotenv
from kafka import KafkaConsumer

# -----------------------------
# Load secrets from .env
# -----------------------------
load_dotenv()

# Kafka consumer settings
consumer = KafkaConsumer(
    'banking_server.public.customers',
    'banking_server.public.accounts',
    'banking_server.public.transactions',
    bootstrap_servers=os.getenv("KAFKA_BOOTSTRAP"),
    auto_offset_reset='earliest',
    enable_auto_commit=True,
    group_id=os.getenv("KAFKA_GROUP"),
    value_deserializer=lambda x: json.loads(x.decode('utf-8'))
)

# MinIO client
s3 = boto3.client(
    's3',
    endpoint_url=os.getenv("MINIO_ENDPOINT"),
    aws_access_key_id=os.getenv("MINIO_ACCESS_KEY"),
    aws_secret_access_key=os.getenv("MINIO_SECRET_KEY")
)
print(s3)

bucket = os.getenv("MINIO_BUCKET")

print(bucket)
# Create bucket if not exists
if bucket not in [b['Name'] for b in s3.list_buckets()['Buckets']]:
    s3.create_bucket(Bucket=bucket)

# Consume and write function
def write_to_minio(table_name, records):
    if not records:
        return
    df = pd.DataFrame(records)
    date_str = datetime.now().strftime('%Y-%m-%d')
    file_path = f'{table_name}_{date_str}.parquet'
    df.to_parquet(file_path, engine='fastparquet', index=False)
    s3_key = f'{table_name}/date={date_str}/{table_name}_{datetime.now().strftime("%H%M%S%f")}.parquet'
    s3.upload_file(file_path, bucket, s3_key)
    os.remove(file_path)
    print(f'✅ Uploaded {len(records)} records to s3://{bucket}/{s3_key}')

# Batch consume and flush partial batches periodically
batch_size = 50
flush_interval = 10
last_flush = time.monotonic()
buffer = {
    'banking_server.public.customers': [],
    'banking_server.public.accounts': [],
    'banking_server.public.transactions': []
}

print("✅ Connected to Kafka. Listening for messages...")
try:
    while True:
        for messages in consumer.poll(timeout_ms=1000).values():
            for message in messages:
                event = message.value
                if not isinstance(event, dict):
                    continue

                payload = event.get("payload", event)
                if not isinstance(payload, dict):
                    continue

                record = payload.get("after")
                if record is None:
                    continue

                topic = message.topic
                buffer[topic].append(record)
                print(f"[{topic}] buffered {len(buffer[topic])} record(s)")

                if len(buffer[topic]) >= batch_size:
                    write_to_minio(topic.split('.')[-1], buffer[topic])
                    buffer[topic] = []

        now = time.monotonic()
        if now - last_flush >= flush_interval:
            for topic, records in buffer.items():
                if records:
                    write_to_minio(topic.split('.')[-1], records)
                    buffer[topic] = []
            last_flush = now
except KeyboardInterrupt:
    print("\nStopping consumer and flushing buffered records...")
    for topic, records in buffer.items():
        if records:
            write_to_minio(topic.split('.')[-1], records)
            buffer[topic] = []
finally:
    consumer.close()