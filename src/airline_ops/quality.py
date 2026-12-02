"""Data-quality checks, run as an explicit pipeline stage.

Each check returns one QualityResult row; the stage writes them all to the
quality results table and fails the job when any blocking check fails.
Checks are plain functions over DataFrames so the same rules run locally,
in CI and on Databricks.
"""

from dataclasses import dataclass

from pyspark.sql import DataFrame, SparkSession
from pyspark.sql import functions as F

from .config import LakehouseConfig
from .io import write_table
from .schemas import FLIGHT_KEY


@dataclass
class QualityResult:
    check: str
    dataset: str
    passed: bool
    failing_rows: int
    detail: str


def silver_unique_flight_key(silver: DataFrame) -> QualityResult:
    dupes = (
        silver.groupBy(*FLIGHT_KEY).count().filter(F.col("count") > 1).count()
    )
    return QualityResult(
        check="silver_unique_flight_key",
        dataset="silver",
        passed=dupes == 0,
        failing_rows=dupes,
        detail="flight natural key must be unique after dedup",
    )


def silver_valid_flags(silver: DataFrame) -> QualityResult:
    bad = silver.filter(F.col("cancelled").isNull() | F.col("diverted").isNull()).count()
    return QualityResult(
        check="silver_valid_flags",
        dataset="silver",
        passed=bad == 0,
        failing_rows=bad,
        detail="cancelled/diverted must be non-null booleans",
    )


def silver_cancelled_have_no_times(silver: DataFrame) -> QualityResult:
    bad = silver.filter(
        F.col("cancelled") & (F.col("arr_time").isNotNull() | F.col("dep_time").isNotNull())
    ).count()
    return QualityResult(
        check="silver_cancelled_have_no_times",
        dataset="silver",
        passed=bad == 0,
        failing_rows=bad,
        detail="cancelled flights must not carry actual departure/arrival times",
    )


def silver_non_negative_measures(silver: DataFrame) -> QualityResult:
    bad = silver.filter(
        (F.col("distance") < 0)
        | (F.col("air_time") < 0)
        | (F.col("taxi_out") < 0)
        | (F.col("taxi_in") < 0)
    ).count()
    return QualityResult(
        check="silver_non_negative_measures",
        dataset="silver",
        passed=bad == 0,
        failing_rows=bad,
        detail="distance, air time and taxi times must be >= 0",
    )


def gold_rates_in_unit_interval(mart: DataFrame) -> QualityResult:
    bad = mart.filter(
        (F.col("on_time_rate") < 0)
        | (F.col("on_time_rate") > 1)
        | (F.col("cancellation_rate") < 0)
        | (F.col("cancellation_rate") > 1)
        | (F.col("diversion_rate") < 0)
        | (F.col("diversion_rate") > 1)
    ).count()
    return QualityResult(
        check="gold_rates_in_unit_interval",
        dataset="gold.agg_carrier_daily",
        passed=bad == 0,
        failing_rows=bad,
        detail="all KPI rates must lie in [0, 1]",
    )


def gold_no_orphan_airports(fact: DataFrame, airports: DataFrame) -> QualityResult:
    ids = airports.select("airport_id").distinct()
    orphans = (
        fact.select(F.col("origin_airport_id").alias("airport_id"))
        .union(fact.select(F.col("dest_airport_id").alias("airport_id")))
        .distinct()
        .join(ids, "airport_id", "left_anti")
        .count()
    )
    return QualityResult(
        check="gold_no_orphan_airports",
        dataset="gold.fact_flights",
        passed=orphans == 0,
        failing_rows=orphans,
        detail="every fact airport id must exist in dim_airport",
    )


SILVER_CHECKS = [
    silver_unique_flight_key,
    silver_valid_flags,
    silver_cancelled_have_no_times,
    silver_non_negative_measures,
]


def run_quality(spark: SparkSession, config: LakehouseConfig) -> list[QualityResult]:
    """Run all checks against the persisted datasets and store results."""
    from .io import read_table

    silver = read_table(spark, config.silver)
    fact = read_table(spark, config.gold_table_path("fact_flights"))
    airports = read_table(spark, config.gold_table_path("dim_airport"))
    daily = read_table(spark, config.gold_table_path("agg_carrier_daily"))

    results = [check(silver) for check in SILVER_CHECKS]
    results.append(gold_rates_in_unit_interval(daily))
    results.append(gold_no_orphan_airports(fact, airports))

    rows = spark.createDataFrame(
        [(r.check, r.dataset, r.passed, r.failing_rows, r.detail) for r in results],
        ["check", "dataset", "passed", "failing_rows", "detail"],
    )
    write_table(rows, config.quality, mode="append")
    return results


def blocking_failures(results: list[QualityResult]) -> list[QualityResult]:
    return [r for r in results if not r.passed]
