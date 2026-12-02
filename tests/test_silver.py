from datetime import datetime, timezone

from airline_ops.silver import conform, deduplicate


def union_all(dfs):
    out = dfs[0]
    for df in dfs[1:]:
        out = out.unionByName(df)
    return out


def test_hhmm_parsed_to_minutes(flight_factory):
    silver = conform(flight_factory(crs_dep=1435, dep_time=30))
    row = silver.first()
    assert row["crs_dep_time_min"] == 14 * 60 + 35
    assert row["dep_time_min"] == 30


def test_cancelled_and_diverted_become_booleans(flight_factory):
    silver = conform(flight_factory(cancelled=1.0, diverted=0.0))
    row = silver.first()
    assert row["cancelled"] is True
    assert row["diverted"] is False


def test_delay_causes_zeroed_for_on_time_arrival(flight_factory):
    # Stray delay-cause values on an on-time flight must not leak downstream.
    silver = conform(flight_factory(arr_delay=3.0, CarrierDelay=12.0))
    assert silver.first()["carrier_delay"] == 0.0


def test_delay_causes_kept_for_late_arrival(flight_factory):
    silver = conform(flight_factory(arr_delay=42.0, CarrierDelay=12.0, WeatherDelay=30.0))
    row = silver.first()
    assert row["carrier_delay"] == 12.0
    assert row["weather_delay"] == 30.0
    assert row["nas_delay"] == 0.0


def test_duplicate_ingestion_keeps_one_row(flight_factory):
    batch1 = flight_factory(batch="b1", arr_delay=8.0)
    batch2 = flight_factory(batch="b2", arr_delay=9.0)  # same flight, re-ingested
    silver = deduplicate(conform(union_all([batch1, batch2])))
    rows = silver.collect()
    assert len(rows) == 1
    # Latest batch wins.
    assert rows[0]["arr_delay_minutes"] == 9.0
    assert rows[0]["ingest_batch_id"] == "b2"


def test_duplicate_ingestion_same_batch_is_stable(flight_factory):
    ts = datetime(2026, 1, 16, tzinfo=timezone.utc)
    a = flight_factory(batch="b1", ingest_ts=ts, arr_delay=8.0)
    b = flight_factory(batch="b1", ingest_ts=ts, arr_delay=8.0)
    silver = deduplicate(conform(a.unionByName(b)))
    assert silver.count() == 1


def test_different_flights_not_deduplicated(flight_factory):
    f1 = flight_factory(flight_number="100")
    f2 = flight_factory(flight_number="101")
    silver = deduplicate(conform(f1.unionByName(f2)))
    assert silver.count() == 2
