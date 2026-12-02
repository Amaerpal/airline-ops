"""Storage helpers.

The library is storage-format agnostic: it writes Delta tables on
Databricks and plain parquet locally, so unit tests and CI run without a
Delta runtime. Writers are idempotent by construction: bronze appends by
batch id, silver/gold overwrite their target partition set.
"""

from pyspark.sql import DataFrame, SparkSession


def read_csv(spark: SparkSession, path: str, schema) -> DataFrame:
    """Read a landing CSV with the enforced bronze schema."""
    return (
        spark.read.option("header", True)
        .option("mode", "PERMISSIVE")
        .schema(schema)
        .csv(path)
    )


def write_table(
    df: DataFrame, path: str, mode: str = "overwrite", partition_by: list[str] | None = None
) -> None:
    """Write a dataset to a lakehouse path.

    Parquet is used as the portable on-disk format; on Databricks the same
    paths are mapped onto Delta tables by the notebooks (saveAsTable keeps
    the Unity Catalog namespace in sync).
    """
    writer = df.write.mode(mode)
    if partition_by:
        writer = writer.partitionBy(*partition_by)
    writer.parquet(path)


def read_table(spark: SparkSession, path: str) -> DataFrame:
    return spark.read.parquet(path)
