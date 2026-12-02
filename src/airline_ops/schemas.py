"""Canonical schemas.

BRONZE_SCHEMA mirrors the subset of the BTS Reporting Carrier On-Time
Performance table that this project consumes. Field names are kept in the
BTS naming so raw CSVs load without a rename step; silver renames to
snake_case. The full BTS data dictionary is at
https://www.transtats.bts.gov/Fields.asp?gnoyr_VQ=FGJ
"""

from pyspark.sql.types import (
    DateType,
    DoubleType,
    IntegerType,
    StringType,
    StructField,
    StructType,
    TimestampType,
)

# Columns of the BTS On-Time Reporting table used downstream, in the
# published BTS naming. Times are local HHMM integers as published by BTS.
BRONZE_SCHEMA = StructType(
    [
        StructField("FlightDate", DateType(), False),
        StructField("Reporting_Airline", StringType(), False),
        StructField("DOT_ID_Reporting_Airline", IntegerType(), True),
        StructField("Flight_Number_Reporting_Airline", StringType(), False),
        StructField("Tail_Number", StringType(), True),
        StructField("OriginAirportID", IntegerType(), False),
        StructField("Origin", StringType(), False),
        StructField("OriginCityName", StringType(), True),
        StructField("OriginState", StringType(), True),
        StructField("DestAirportID", IntegerType(), False),
        StructField("Dest", StringType(), False),
        StructField("DestCityName", StringType(), True),
        StructField("DestState", StringType(), True),
        StructField("CRSDepTime", IntegerType(), False),
        StructField("DepTime", IntegerType(), True),
        StructField("DepDelayMinutes", DoubleType(), True),
        StructField("TaxiOut", DoubleType(), True),
        StructField("WheelsOff", IntegerType(), True),
        StructField("WheelsOn", IntegerType(), True),
        StructField("TaxiIn", DoubleType(), True),
        StructField("CRSArrTime", IntegerType(), False),
        StructField("ArrTime", IntegerType(), True),
        StructField("ArrDelayMinutes", DoubleType(), True),
        StructField("Cancelled", DoubleType(), False),
        StructField("CancellationCode", StringType(), True),
        StructField("Diverted", DoubleType(), False),
        StructField("CRSElapsedTime", DoubleType(), True),
        StructField("ActualElapsedTime", DoubleType(), True),
        StructField("AirTime", DoubleType(), True),
        StructField("Distance", DoubleType(), True),
        StructField("DistanceGroup", IntegerType(), True),
        StructField("CarrierDelay", DoubleType(), True),
        StructField("WeatherDelay", DoubleType(), True),
        StructField("NASDelay", DoubleType(), True),
        StructField("SecurityDelay", DoubleType(), True),
        StructField("LateAircraftDelay", DoubleType(), True),
        StructField("Year", IntegerType(), False),
        StructField("Quarter", IntegerType(), False),
        StructField("Month", IntegerType(), False),
        StructField("DayofMonth", IntegerType(), False),
        StructField("DayOfWeek", IntegerType(), False),
    ]
)

# Lineage columns bronze adds to every record.
AUDIT_SCHEMA = StructType(
    [
        StructField("ingest_batch_id", StringType(), False),
        StructField("ingest_ts", TimestampType(), False),
        StructField("source_file", StringType(), False),
    ]
)

# Natural key identifying one scheduled flight leg within a day.
FLIGHT_KEY = [
    "flight_date",
    "reporting_airline",
    "flight_number",
    "origin_airport_id",
    "dest_airport_id",
    "crs_dep_time",
]

# BTS convention: a flight is "on time" when it arrives within 15 minutes
# of schedule. Delay-cause minutes are only published for late arrivals.
ON_TIME_THRESHOLD_MIN = 15

# Delay cause columns, in BTS naming, populated only when ArrDelayMinutes >= 15.
DELAY_CAUSES = [
    "carrier_delay",
    "weather_delay",
    "nas_delay",
    "security_delay",
    "late_aircraft_delay",
]
