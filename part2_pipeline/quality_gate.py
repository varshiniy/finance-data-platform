from datetime import date
from pyspark.sql import SparkSession
from pyspark.sql.functions import col, count, trim
from pyspark.sql.window import Window
from pyspark.sql.functions import row_number

LANDING_BUCKET = "finance-data-landing"
S3_ENDPOINT = "http://localhost:4566"
TODAY = date.today().isoformat()


RAW_PATH = f"s3a://{LANDING_BUCKET}/raw/{TODAY}/transactions.csv"
CLEAN_PATH = f"s3a://{LANDING_BUCKET}/clean/{TODAY}/"
QUARANTINE_PATH = f"s3a://{LANDING_BUCKET}/_quarantine/{TODAY}/"

spark = (
    SparkSession.builder
    .appName("finance-quality-gate")
    .config("spark.jars.packages", "org.apache.hadoop:hadoop-aws:3.4.1,com.amazonaws:aws-java-sdk-bundle:1.12.787")
    .config("spark.driver.host", "127.0.0.1")
    .config("spark.driver.bindAddress", "127.0.0.1")
    .config("spark.hadoop.fs.s3a.endpoint", S3_ENDPOINT)
    .config("spark.hadoop.fs.s3a.access.key", "test")
    .config("spark.hadoop.fs.s3a.secret.key", "test")
    .config("spark.hadoop.fs.s3a.path.style.access", "true")
    .config("spark.hadoop.fs.s3a.connection.ssl.enabled", "false")
    .config("spark.hadoop.fs.s3a.impl", "org.apache.hadoop.fs.s3a.S3AFileSystem")
    .getOrCreate()
)

spark.sparkContext.setLogLevel("WARN")

def read_raw():
    df = spark.read.option("header", True).csv(RAW_PATH)
    df = df.withColumn("amount", col("amount").cast("double"))
    print(f"Read {df.count()} raw records from {RAW_PATH}")
    return df


def validate(df):
    has_id = col("transaction_id").isNotNull() & (trim(col("transaction_id")) != "")
    positive_amount = col("amount").isNotNull() & (col("amount") > 0)

    # Flag duplicates
    dedup_window = Window.partitionBy("transaction_id").orderBy("transaction_id")
    df = df.withColumn("_dup_rank", row_number().over(dedup_window))
    is_first_occurrence = col("_dup_rank") == 1

    df = df.withColumn("_valid", has_id & positive_amount & is_first_occurrence)

    clean_df = df.filter(col("_valid")).drop("_valid", "_dup_rank")
    quarantine_df = df.filter(~col("_valid")).drop("_valid", "_dup_rank")

    return clean_df, quarantine_df

def log_summary(raw_count, clean_df, quarantine_df):
    clean_count = clean_df.count()
    quarantine_count = quarantine_df.count()

    print(f"\n Quality Gate Summary ({TODAY}) ")
    print(f"Total records:      {raw_count}")
    print(f"Passed validation:  {clean_count}")
    print(f"Quarantined:        {quarantine_count}")

    if quarantine_count > 0:
        print("\nQuarantined records:")
        quarantine_df.show(truncate=False)

def write_outputs(clean_df, quarantine_df):
    clean_df.write.mode("overwrite").option("header", True).csv(CLEAN_PATH)
    print(f"Wrote clean records to {CLEAN_PATH}")

    if quarantine_df.count() > 0:
        quarantine_df.write.mode("overwrite").option("header", True).csv(QUARANTINE_PATH)
        print(f"Wrote quarantined records to {QUARANTINE_PATH}")


if __name__ == "__main__":
    raw_df = read_raw()
    raw_count = raw_df.count()

    clean_df, quarantine_df = validate(raw_df)
    log_summary(raw_count, clean_df, quarantine_df)
    write_outputs(clean_df, quarantine_df)

    spark.stop()