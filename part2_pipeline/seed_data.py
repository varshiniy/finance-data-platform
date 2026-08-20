import json
import random
import uuid
import csv
import io
from datetime import date

import boto3
from faker import Faker

fake = Faker()

LANDING_BUCKET = "finance-data-landing"
S3_ENDPOINT = "http://localhost:4566"
TODAY = date.today().isoformat()

CATEGORIES = ["groceries", "utilities", "entertainment", "travel", "dining", "healthcare"]

s3 = boto3.client(
    "s3",
    endpoint_url=S3_ENDPOINT,
    aws_access_key_id="test",
    aws_secret_access_key="test",
    region_name="us-east-1",
)

def generate_transaction():
    return {
        "transaction_id": str(uuid.uuid4()),
        "customer_name": fake.name(),
        "category": random.choice(CATEGORIES),
        "amount": round(random.uniform(5.0, 500.0), 2),
        "date": TODAY,
    }

def generate_daily_batch(n_good=48):
    records = [generate_transaction() for _ in range(n_good)]

    # Malformed record 1: missing primary key
    bad_missing_id = generate_transaction()
    bad_missing_id["transaction_id"] = None
    records.append(bad_missing_id)

    # Malformed record 2: negative amount
    bad_negative_amount = generate_transaction()
    bad_negative_amount["amount"] = -42.50
    records.append(bad_negative_amount)

    random.shuffle(records)
    return records

def upload_batch(records):
    buffer = io.StringIO()
    fieldnames = ["transaction_id", "customer_name", "category", "amount", "date"]

    writer = csv.DictWriter(buffer, fieldnames=fieldnames)
    writer.writeheader()
    writer.writerows(records)

    key = f"raw/{TODAY}/transactions.csv"
    s3.put_object(
        Bucket=LANDING_BUCKET,
        Key=key,
        Body=buffer.getvalue().encode("utf-8"),
    )
    print(f"Uploaded {len(records)} records to s3://{LANDING_BUCKET}/{key}")

if __name__ == "__main__":
    batch = generate_daily_batch()
    upload_batch(batch)