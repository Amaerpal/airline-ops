"""Bronze layer: schema-enforced, append-only ingestion.

Bronze never transforms business values. It attaches lineage (batch id,
ingest timestamp, source file) and persists the raw record exactly as it
landed, so silver can always be rebuilt from bronze.
"""

from datetime import datetime, timezone

from pyspark.sql import DataFrame, SparkSession
from pyspark.sql import functions as F

from .config import LakehouseConfig
from .io import read_csv, write_table
from .schemas import BRONZE_SCHEMA


def ingest_csv(
    spark: SparkSession,
    config: LakehouseConfig,
    source_path: str,
    batch_id: str | None = None,
    ingest_ts: datetime | None = None,
) -> DataFrame:
    """Ingest one BTS on-time CSV into the bronze dataset.

    batch_id defaults to a UTC timestamp; callers running many files in one
    job pass an explicit id so the whole run shares one batch.
    """
    batch_id = batch_id or datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    ingest_ts = ingest_ts or datetime.now(timezone.utc)

    raw = read_csv(spark, source_path, BRONZE_SCHEMA)
    bronze = (
        raw.withColumn("ingest_batch_id", F.lit(batch_id))
        .withColumn("ingest_ts", F.lit(ingest_ts))
        .withColumn("source_file", F.input_file_name())
    )
    write_table(bronze, config.bronze, mode="append", partition_by=["Year", "Month"])
    return bronze
