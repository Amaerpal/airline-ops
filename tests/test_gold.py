from airline_ops.gold import agg_carrier_daily, dim_airport, fact_flights
from airline_ops.silver import conform


def _silver(*flights):
    out = flights[0]
    for df in flights[1:]:
        out = out.unionByName(df)
    return conform(out)


def _daily_row(daily):
    rows = daily.collect()
    assert len(rows) == 1
    return rows[0]


def test_on_time_rate_excludes_cancelled_diverted_and_unknown(flight_factory):
    silver = _silver(
        flight_factory(flight_number="100", arr_delay=5.0),          # on time
        flight_factory(flight_number="101", arr_delay=40.0),         # late
        flight_factory(flight_number="102", cancelled=1.0, dep_time=None,
                       dep_delay=None, arr_delay=None, CancellationCode="A"),
        flight_factory(flight_number="103", diverted=1.0, arr_delay=None),
        flight_factory(flight_number="104", arr_delay=None),         # unknown outcome
    )
    row = _daily_row(agg_carrier_daily(fact_flights(silver)))
    assert row["scheduled_flights"] == 5
    assert row["operated_flights"] == 3
    assert row["on_time_eligible_flights"] == 2
    assert row["on_time_flights"] == 1
    assert row["on_time_rate"] == 0.5


def test_cancellation_and_diversion_reported_separately(flight_factory):
    silver = _silver(
        flight_factory(flight_number="100", arr_delay=5.0),
        flight_factory(flight_number="101", cancelled=1.0, dep_time=None,
                       dep_delay=None, arr_delay=None, CancellationCode="B"),
        flight_factory(flight_number="102", diverted=1.0, arr_delay=None),
        flight_factory(flight_number="103", diverted=1.0, arr_delay=None),
    )
    row = _daily_row(agg_carrier_daily(fact_flights(silver)))
    assert row["cancellation_rate"] == 0.25
    assert row["diversion_rate"] == 0.5
    # Diverted flights never appear in the on-time denominator.
    assert row["on_time_eligible_flights"] == 1
    assert row["on_time_rate"] == 1.0


def test_all_cancelled_gives_null_on_time_rate_not_division_error(flight_factory):
    silver = _silver(
        flight_factory(flight_number="100", cancelled=1.0, dep_time=None,
                       dep_delay=None, arr_delay=None, CancellationCode="C"),
    )
    row = _daily_row(agg_carrier_daily(fact_flights(silver)))
    assert row["on_time_rate"] is None
    assert row["cancellation_rate"] == 1.0


def test_dim_airport_stable_id_keeps_newest_label(flight_factory):
    silver = _silver(
        flight_factory(origin_id=10397, origin="ATL", batch="b1"),
        flight_factory(flight_number="101", origin_id=10397, origin="ATL",
                       OriginCityName="Atlanta (Hartsfield-Jackson), GA", batch="b2"),
    )
    dim = dim_airport(silver)
    atl = dim.filter(dim.airport_id == 10397).collect()
    assert len(atl) == 1
    assert atl[0]["city_name"] == "Atlanta (Hartsfield-Jackson), GA"


def test_route_id_is_direction_aware(flight_factory):
    silver = _silver(
        flight_factory(flight_number="100", origin_id=10397, dest_id=13930),
        flight_factory(flight_number="101", origin_id=13930, origin="ORD",
                       dest_id=10397, dest="ATL"),
    )
    routes = {r["route_id"] for r in fact_flights(silver).collect()}
    assert routes == {"10397-13930", "13930-10397"}
