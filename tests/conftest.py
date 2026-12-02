import os
import sys
from datetime import date, datetime, timezone

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from pyspark.sql import SparkSession  # noqa: E402
from pyspark.sql.types import StructType  # noqa: E402

from airline_ops.schemas import AUDIT_SCHEMA, BRONZE_SCHEMA  # noqa: E402

BRONZE_ROW_SCHEMA = StructType(BRONZE_SCHEMA.fields + AUDIT_SCHEMA.fields)


@pytest.fixture(scope="session")
def spark():
    session = (
        SparkSession.builder.master("local[2]")
        .appName("airline-ops-tests")
        .config("spark.sql.shuffle.partitions", "4")
        .config("spark.ui.enabled", "false")
        .getOrCreate()
    )
    session.sparkContext.setLogLevel("ERROR")
    yield session
    session.stop()


def make_flight(
    spark,
    *,
    flight_date=date(2026, 1, 15),
    airline="AA",
    flight_number="100",
    origin_id=10397,
    origin="ATL",
    dest_id=13930,
    dest="ORD",
    crs_dep=1435,
    dep_time=1440,
    dep_delay=5.0,
    arr_delay=8.0,
    cancelled=0.0,
    diverted=0.0,
    batch="b1",
    ingest_ts=datetime(2026, 1, 16, tzinfo=timezone.utc),
    **overrides,
):
    """One bronze-shaped flight row with sensible operated defaults."""
    row = {
        "FlightDate": flight_date,
        "Reporting_Airline": airline,
        "DOT_ID_Reporting_Airline": 19805,
        "Flight_Number_Reporting_Airline": flight_number,
        "Tail_Number": "N123AA",
        "OriginAirportID": origin_id,
        "Origin": origin,
        "OriginCityName": "Atlanta, GA",
        "OriginState": "GA",
        "DestAirportID": dest_id,
        "Dest": dest,
        "DestCityName": "Chicago, IL",
        "DestState": "IL",
        "CRSDepTime": crs_dep,
        "DepTime": dep_time,
        "DepDelayMinutes": dep_delay,
        "TaxiOut": 15.0,
        "WheelsOff": 1455,
        "WheelsOn": 1605,
        "TaxiIn": 7.0,
        "CRSArrTime": 1550,
        "ArrTime": 1558,
        "ArrDelayMinutes": arr_delay,
        "Cancelled": cancelled,
        "CancellationCode": None,
        "Diverted": diverted,
        "CRSElapsedTime": 135.0,
        "ActualElapsedTime": 137.0,
        "AirTime": 115.0,
        "Distance": 606.0,
        "DistanceGroup": 3,
        "CarrierDelay": None,
        "WeatherDelay": None,
        "NASDelay": None,
        "SecurityDelay": None,
        "LateAircraftDelay": None,
        "Year": flight_date.year,
        "Quarter": (flight_date.month - 1) // 3 + 1,
        "Month": flight_date.month,
        "DayofMonth": flight_date.day,
        "DayOfWeek": flight_date.isoweekday(),
        "ingest_batch_id": batch,
        "ingest_ts": ingest_ts,
        "source_file": "synthetic.csv",
    }
    row.update(overrides)
    return spark.createDataFrame([row], schema=BRONZE_ROW_SCHEMA)


@pytest.fixture()
def flight_factory(spark):
    def build(**kwargs):
        return make_flight(spark, **kwargs)

    return build
