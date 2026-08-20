from datetime import date

from pyspark.sql import SparkSession
from pyspark.sql.functions import col, count, sum as spark_sum, round as spark_round, lit

# ---------- Config ----------

LANDING_BUCKET = "finance-data-landing"
CURATED_BUCKET = "finance-data-curated"
S3_ENDPOINT = "http://localhost:4566"
TODAY = date.today().isoformat()

CLEAN_PATH = f"s3a://{LANDING_BUCKET}/clean/{TODAY}/"
CURATED_PATH = f"s3a://{CURATED_BUCKET}/daily_category_metrics/"


spark = (
    SparkSession.builder
    .appName("finance-transform")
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


def read_clean():
    df = spark.read.option("header", True).csv(CLEAN_PATH)
    df = df.withColumn("amount", col("amount").cast("double"))
    print(f"Read {df.count()} clean records from {CLEAN_PATH}")
    return df


def aggregate(df):
    df = df.withColumn("date", lit(TODAY))

    agg_df = (
        df.groupBy("date", "category")
        .agg(
            spark_round(spark_sum("amount"), 2).alias("total_spend"),
            count("*").alias("transaction_count"),
        )
        .orderBy("category")
    )
    return agg_df


def write_curated(agg_df):
    (
        agg_df.write
        .mode("overwrite")
        .partitionBy("date")
        .parquet(CURATED_PATH)
    )
    print(f"Wrote aggregated metrics to {CURATED_PATH} (partitioned by date)")


if __name__ == "__main__":
    clean_df = read_clean()
    agg_df = aggregate(clean_df)

    print("\nDaily Category Metrics")
    agg_df.show(truncate=False)

    write_curated(agg_df)

    spark.stop()
