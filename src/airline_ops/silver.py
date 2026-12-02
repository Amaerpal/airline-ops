"""Silver layer: one clean, deduplicated row per flight.

Responsibilities:
  * rename BTS columns to snake_case and normalize types
  * parse local HHMM clock fields to minutes after midnight
  * normalize cancelled/diverted to booleans
  * deduplicate on the flight natural key, keeping the latest ingest batch

Silver deliberately keeps cancelled and diverted flights as rows: they are
part of the schedule picture and the gold layer reports them separately
from the on-time metric.
"""

from pyspark.sql import DataFrame, SparkSession
from pyspark.sql import functions as F
from pyspark.sql.window import Window

from .config import LakehouseConfig
from .io import read_table, write_table
from .schemas import DELAY_CAUSES, FLIGHT_KEY

_RENAME = {
    "FlightDate": "flight_date",
    "Reporting_Airline": "reporting_airline",
    "DOT_ID_Reporting_Airline": "dot_id_reporting_airline",
    "Flight_Number_Reporting_Airline": "flight_number",
    "Tail_Number": "tail_number",
    "OriginAirportID": "origin_airport_id",
    "Origin": "origin",
    "OriginCityName": "origin_city_name",
    "OriginState": "origin_state",
    "DestAirportID": "dest_airport_id",
    "Dest": "dest",
    "DestCityName": "dest_city_name",
    "DestState": "dest_state",
    "CRSDepTime": "crs_dep_time",
    "DepTime": "dep_time",
    "DepDelayMinutes": "dep_delay_minutes",
    "TaxiOut": "taxi_out",
    "WheelsOff": "wheels_off",
    "WheelsOn": "wheels_on",
    "TaxiIn": "taxi_in",
    "CRSArrTime": "crs_arr_time",
    "ArrTime": "arr_time",
    "ArrDelayMinutes": "arr_delay_minutes",
    "Cancelled": "cancelled",
    "CancellationCode": "cancellation_code",
    "Diverted": "diverted",
    "CRSElapsedTime": "crs_elapsed_time",
    "ActualElapsedTime": "actual_elapsed_time",
    "AirTime": "air_time",
    "Distance": "distance",
    "DistanceGroup": "distance_group",
    "CarrierDelay": "carrier_delay",
    "WeatherDelay": "weather_delay",
    "NASDelay": "nas_delay",
    "SecurityDelay": "security_delay",
    "LateAircraftDelay": "late_aircraft_delay",
}


def _hhmm_to_minutes(col: str) -> F.Column:
    """Convert a local HHMM integer (e.g. 1435) to minutes after midnight.

    BTS publishes actual times only for flights that operated, so null
    stays null; values are defensively modded against 2400 quirks.
    """
    c = F.col(col)
    return F.when(c.isNull(), F.lit(None)).otherwise((F.floor(c / 100) * 60 + (c % 100)) % 1440)


def conform(bronze: DataFrame) -> DataFrame:
    """Rename, retype and normalize a bronze dataset into silver shape."""
    df = bronze
    for old, new in _RENAME.items():
        df = df.withColumnRenamed(old, new)

    df = (
        df.withColumn("cancelled", (F.col("cancelled") == 1.0).cast("boolean"))
        .withColumn("diverted", (F.col("diverted") == 1.0).cast("boolean"))
        .withColumn("crs_dep_time_min", _hhmm_to_minutes("crs_dep_time"))
        .withColumn("dep_time_min", _hhmm_to_minutes("dep_time"))
        .withColumn("crs_arr_time_min", _hhmm_to_minutes("crs_arr_time"))
        .withColumn("arr_time_min", _hhmm_to_minutes("arr_time"))
        .withColumn("cancellation_code", F.upper(F.trim(F.col("cancellation_code"))))
    )

    # Delay-cause minutes are only meaningful for operated flights that
    # arrived 15+ minutes late; zero them out elsewhere so gold sums stay
    # clean even when a source file carries stray values.
    for cause in DELAY_CAUSES:
        df = df.withColumn(
            cause,
            F.when(
                (~F.col("cancelled")) & (~F.col("diverted")) & (F.col("arr_delay_minutes") >= 15),
                F.coalesce(F.col(cause), F.lit(0.0)),
            ).otherwise(F.lit(0.0)),
        )
    return df


def deduplicate(df: DataFrame) -> DataFrame:
    """Keep exactly one row per flight natural key.

    Re-ingesting the same file must not double-count flights: the row from
    the latest ingest batch wins, ties broken by ingest timestamp. Ordering
    is deterministic so reruns produce identical silver output.
    """
    window = Window.partitionBy(*FLIGHT_KEY).orderBy(
        F.col("ingest_batch_id").desc(), F.col("ingest_ts").desc()
    )
    return (
        df.withColumn("_rn", F.row_number().over(window))
        .filter(F.col("_rn") == 1)
        .drop("_rn")
    )


def build_silver(spark: SparkSession, config: LakehouseConfig) -> DataFrame:
    """Rebuild the silver flights dataset from bronze."""
    bronze = read_table(spark, config.bronze)
    silver = deduplicate(conform(bronze))
    write_table(silver, config.silver, mode="overwrite", partition_by=["Year", "Month"])
    return silver
