from airline_ops.gold import agg_carrier_daily, dim_airport, fact_flights
from airline_ops.quality import (
    gold_no_orphan_airports,
    gold_rates_in_unit_interval,
    silver_cancelled_have_no_times,
    silver_unique_flight_key,
)
from airline_ops.silver import conform


def test_unique_key_check_flags_duplicates(flight_factory):
    silver = conform(flight_factory().unionByName(flight_factory()))
    result = silver_unique_flight_key(silver)
    assert not result.passed
    assert result.failing_rows == 1


def test_cancelled_with_times_is_flagged(flight_factory):
    silver = conform(flight_factory(cancelled=1.0))  # still carries dep/arr times
    result = silver_cancelled_have_no_times(silver)
    assert not result.passed


def test_gold_checks_pass_on_clean_data(flight_factory):
    silver = conform(flight_factory())
    fact = fact_flights(silver)
    assert gold_rates_in_unit_interval(agg_carrier_daily(fact)).passed
    assert gold_no_orphan_airports(fact, dim_airport(silver)).passed
