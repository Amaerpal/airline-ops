"""Gold layer: star schema and pre-aggregated marts.

Tables:
  * dim_airport       one row per stable BTS airport id
  * dim_carrier       one row per reporting carrier
  * dim_date          one row per flight date present in the data
  * fact_flights      one row per flight leg with derived attributes
  * agg_carrier_daily daily KPIs per carrier (on-time, cancellation,
                      diversion reported separately)
  * agg_route_monthly monthly KPIs per directional route

Metric contract (mirrors docs/data-dictionary.md):
  * on_time_rate      share of ArrDelayMinutes < 15 among on_time_eligible
  * cancellation_rate cancelled flights over all scheduled flights
  * diversion_rate    diverted flights over all scheduled flights
"""

from pyspark.sql import DataFrame, SparkSession
from pyspark.sql import functions as F
from pyspark.sql.window import Window

from .config import LakehouseConfig
from .features import add_derived
from .io import read_table, write_table
from .schemas import DELAY_CAUSES

FACT_COLUMNS = [
    "flight_date",
    "reporting_airline",
    "dot_id_reporting_airline",
    "flight_number",
    "tail_number",
    "origin_airport_id",
    "dest_airport_id",
    "route_id",
    "crs_dep_time_min",
    "dep_time_min",
    "crs_arr_time_min",
    "arr_time_min",
    "dep_delay_minutes",
    "arr_delay_minutes",
    "taxi_out",
    "taxi_in",
    "air_time",
    "distance",
    "distance_group",
    "cancelled",
    "cancellation_code",
    "diverted",
    "operated",
    "on_time_eligible",
    "is_on_time",
    "is_delayed_15",
    "dep_delay_bucket",
    *DELAY_CAUSES,
]


def _latest_per_id(df: DataFrame, id_col: str, attr_cols: list[str]) -> DataFrame:
    """Keep the most recently ingested attribute set per stable id.

    Airport ids are stable in BTS while names/codes can be corrected over
    time, so the dimension carries the newest label seen for each id.
    """
    window = Window.partitionBy(id_col).orderBy(
        F.col("ingest_batch_id").desc(), F.col("ingest_ts").desc()
    )
    return (
        df.withColumn("_rn", F.row_number().over(window))
        .filter(F.col("_rn") == 1)
        .select(id_col, *attr_cols)
    )


def dim_airport(silver: DataFrame) -> DataFrame:
    origins = silver.select(
        F.col("origin_airport_id").alias("airport_id"),
        F.col("origin").alias("airport_code"),
        F.col("origin_city_name").alias("city_name"),
        F.col("origin_state").alias("state"),
        "ingest_batch_id",
        "ingest_ts",
    )
    dests = silver.select(
        F.col("dest_airport_id").alias("airport_id"),
        F.col("dest").alias("airport_code"),
        F.col("dest_city_name").alias("city_name"),
        F.col("dest_state").alias("state"),
        "ingest_batch_id",
        "ingest_ts",
    )
    return _latest_per_id(
        origins.unionByName(dests), "airport_id", ["airport_code", "city_name", "state"]
    )


def dim_carrier(silver: DataFrame) -> DataFrame:
    return _latest_per_id(
        silver.select(
            F.col("reporting_airline").alias("carrier_code"),
            F.col("dot_id_reporting_airline").alias("dot_id"),
            "ingest_batch_id",
            "ingest_ts",
        ),
        "carrier_code",
        ["dot_id"],
    )


def dim_date(silver: DataFrame) -> DataFrame:
    return (
        silver.select("flight_date")
        .distinct()
        .withColumn("year", F.year("flight_date"))
        .withColumn("quarter", F.quarter("flight_date"))
        .withColumn("month", F.month("flight_date"))
        .withColumn("day_of_month", F.dayofmonth("flight_date"))
        .withColumn("day_of_week", F.dayofweek("flight_date"))
        .withColumn("is_weekend", F.dayofweek("flight_date").isin(1, 7))
    )


def fact_flights(silver: DataFrame) -> DataFrame:
    return add_derived(silver).select(*FACT_COLUMNS)


def _kpi_aggregates(group_cols: list[str]) -> list[F.Column]:
    return [
        F.count("*").alias("scheduled_flights"),
        F.sum(F.col("operated").cast("int")).alias("operated_flights"),
        F.sum(F.col("cancelled").cast("int")).alias("cancelled_flights"),
        F.sum(F.col("diverted").cast("int")).alias("diverted_flights"),
        F.sum(F.col("on_time_eligible").cast("int")).alias("on_time_eligible_flights"),
        F.sum(F.when(F.col("is_on_time"), 1).otherwise(0)).alias("on_time_flights"),
        F.avg(F.when(F.col("operated"), F.col("dep_delay_minutes"))).alias("avg_dep_delay_min"),
        F.avg(F.when(F.col("on_time_eligible"), F.col("arr_delay_minutes"))).alias(
            "avg_arr_delay_min"
        ),
        F.avg(F.when(F.col("operated"), F.col("taxi_out"))).alias("avg_taxi_out_min"),
        F.sum("carrier_delay").alias("carrier_delay_min"),
        F.sum("weather_delay").alias("weather_delay_min"),
        F.sum("nas_delay").alias("nas_delay_min"),
        F.sum("security_delay").alias("security_delay_min"),
        F.sum("late_aircraft_delay").alias("late_aircraft_delay_min"),
    ]


def _with_rates(df: DataFrame) -> DataFrame:
    return (
        df.withColumn(
            "on_time_rate",
            F.when(
                F.col("on_time_eligible_flights") > 0,
                F.col("on_time_flights") / F.col("on_time_eligible_flights"),
            ),
        )
        .withColumn("cancellation_rate", F.col("cancelled_flights") / F.col("scheduled_flights"))
        .withColumn("diversion_rate", F.col("diverted_flights") / F.col("scheduled_flights"))
    )


def agg_carrier_daily(fact: DataFrame) -> DataFrame:
    grouped = fact.groupBy("flight_date", "reporting_airline").agg(*_kpi_aggregates([]))
    return _with_rates(grouped)


def agg_route_monthly(fact: DataFrame) -> DataFrame:
    with_period = fact.withColumn("year", F.year("flight_date")).withColumn(
        "month", F.month("flight_date")
    )
    grouped = with_period.groupBy(
        "year", "month", "route_id", "origin_airport_id", "dest_airport_id"
    ).agg(*_kpi_aggregates([]))
    return _with_rates(grouped)


GOLD_TABLES = {
    "dim_airport": dim_airport,
    "dim_carrier": dim_carrier,
    "dim_date": dim_date,
    "fact_flights": fact_flights,
    "agg_carrier_daily": agg_carrier_daily,
    "agg_route_monthly": agg_route_monthly,
}


def build_gold(spark: SparkSession, config: LakehouseConfig) -> dict[str, DataFrame]:
    """Rebuild every gold table from silver."""
    silver = read_table(spark, config.silver)
    fact = fact_flights(silver)

    fact_backed = {"fact_flights", "agg_carrier_daily", "agg_route_monthly"}
    built: dict[str, DataFrame] = {}
    for name, builder in GOLD_TABLES.items():
        source = fact if name in fact_backed else silver
        df = builder(source)
        write_table(df, config.gold_table_path(name), mode="overwrite")
        built[name] = df
    return built
