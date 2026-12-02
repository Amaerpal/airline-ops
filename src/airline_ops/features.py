"""Derived flight attributes shared by the gold layer and notebooks."""

from pyspark.sql import DataFrame
from pyspark.sql import functions as F

from .schemas import ON_TIME_THRESHOLD_MIN


def add_derived(silver: DataFrame) -> DataFrame:
    """Add reporting attributes to a silver flights dataset.

    Eligibility flags are the single source of truth for the headline
    metrics; gold aggregations never re-derive them.

    * operated: not cancelled and not diverted (the flight ran its leg)
    * on_time_eligible: operated and arrival outcome is known
    * is_on_time: arrived within the BTS 15-minute threshold
    * route_id: stable BTS airport IDs, direction-aware
    """
    df = (
        silver.withColumn("operated", (~F.col("cancelled")) & (~F.col("diverted")))
        .withColumn(
            "on_time_eligible",
            F.col("operated") & F.col("arr_delay_minutes").isNotNull(),
        )
        .withColumn(
            "is_on_time",
            F.when(
                F.col("on_time_eligible"),
                F.col("arr_delay_minutes") < ON_TIME_THRESHOLD_MIN,
            ).otherwise(F.lit(None)),
        )
        .withColumn(
            "route_id",
            F.concat_ws("-", F.col("origin_airport_id"), F.col("dest_airport_id")),
        )
        .withColumn(
            "dep_delay_bucket",
            F.when(F.col("dep_delay_minutes").isNull(), F.lit("unknown"))
            .when(F.col("dep_delay_minutes") < 0, F.lit("early"))
            .when(F.col("dep_delay_minutes") < 15, F.lit("0-14"))
            .when(F.col("dep_delay_minutes") < 60, F.lit("15-59"))
            .otherwise(F.lit("60+")),
        )
        .withColumn("is_delayed_15", F.col("arr_delay_minutes") >= ON_TIME_THRESHOLD_MIN)
    )
    return df
