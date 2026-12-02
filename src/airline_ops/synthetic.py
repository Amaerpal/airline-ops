"""Deterministic synthetic BTS on-time data generator.

Produces CSVs shaped exactly like the BTS Reporting Carrier On-Time
Performance extract, including the messy parts: cancelled flights with no
actual times, diverted flights with no arrival outcome, a small share of
operated flights with unknown arrival delay, and realistic delay-cause
attribution for late arrivals. Same seed, same files, every run.

Usage:
    python -m airline_ops.synthetic --out data/landing --seed 42
"""

import argparse
import csv
import random
from dataclasses import dataclass
from datetime import date, timedelta
from pathlib import Path

# Stable BTS-style airport ids; codes/cities ride along as attributes.
AIRPORTS = [
    (10397, "ATL", "Atlanta, GA", "GA"),
    (11298, "DFW", "Dallas/Fort Worth, TX", "TX"),
    (11292, "DEN", "Denver, CO", "CO"),
    (13930, "ORD", "Chicago, IL", "IL"),
    (12892, "LAX", "Los Angeles, CA", "CA"),
    (12478, "JFK", "New York, NY", "NY"),
    (14771, "SFO", "San Francisco, CA", "CA"),
    (14747, "SEA", "Seattle, WA", "WA"),
    (10721, "BOS", "Boston, MA", "MA"),
    (13303, "MIA", "Miami, FL", "FL"),
]

CARRIERS = [
    ("AA", 19805, "American Airlines"),
    ("DL", 19790, "Delta Air Lines"),
    ("UA", 19977, "United Airlines"),
    ("WN", 19393, "Southwest Airlines"),
    ("B6", 20409, "JetBlue Airways"),
]

# Share of scheduled flights in each outcome bucket.
P_CANCELLED = 0.02
P_DIVERTED = 0.008
P_UNKNOWN_ARRIVAL = 0.02  # operated but arrival outcome missing

CANCELLATION_CODES = ["A", "B", "C", "D"]  # carrier, weather, NAS, security

HEADER = [
    "FlightDate", "Reporting_Airline", "DOT_ID_Reporting_Airline",
    "Flight_Number_Reporting_Airline", "Tail_Number", "OriginAirportID", "Origin",
    "OriginCityName", "OriginState", "DestAirportID", "Dest", "DestCityName",
    "DestState", "CRSDepTime", "DepTime", "DepDelayMinutes", "TaxiOut", "WheelsOff",
    "WheelsOn", "TaxiIn", "CRSArrTime", "ArrTime", "ArrDelayMinutes", "Cancelled",
    "CancellationCode", "Diverted", "CRSElapsedTime", "ActualElapsedTime", "AirTime",
    "Distance", "DistanceGroup", "CarrierDelay", "WeatherDelay", "NASDelay",
    "SecurityDelay", "LateAircraftDelay", "Year", "Quarter", "Month", "DayofMonth",
    "DayOfWeek",
]


@dataclass(frozen=True)
class Route:
    origin: tuple
    dest: tuple
    distance: float
    block_min: int


ROUTES = [
    Route(AIRPORTS[0], AIRPORTS[3], 606, 125),   # ATL-ORD
    Route(AIRPORTS[1], AIRPORTS[4], 1235, 185),  # DFW-LAX
    Route(AIRPORTS[2], AIRPORTS[7], 1024, 165),  # DEN-SEA
    Route(AIRPORTS[5], AIRPORTS[8], 187, 60),    # JFK-BOS
    Route(AIRPORTS[6], AIRPORTS[4], 337, 85),    # SFO-LAX
    Route(AIRPORTS[9], AIRPORTS[5], 1089, 175),  # MIA-JFK
    Route(AIRPORTS[3], AIRPORTS[2], 888, 150),   # ORD-DEN
    Route(AIRPORTS[7], AIRPORTS[6], 679, 130),   # SEA-SFO
]


def _hhmm(minutes: int) -> int:
    minutes %= 1440
    return (minutes // 60) * 100 + (minutes % 60)


def _distance_group(distance: float) -> int:
    return max(1, int(distance // 250) + 1)


def _split_delay(total: float, rng: random.Random) -> tuple[float, float, float, float, float]:
    """Attribute late-arrival minutes across the five BTS delay causes."""
    weights = [rng.random() for _ in range(5)]
    weights[3] = min(weights[3], 0.05)  # security delays are rare
    s = sum(weights)
    parts = [round(total * w / s, 2) for w in weights]
    return tuple(parts)  # carrier, weather, nas, security, late_aircraft


def _flight_row(rng: random.Random, day: date, carrier: tuple, route: Route, seq: int) -> dict:
    code, dot_id, _name = carrier
    sched_dep = rng.randrange(360, 1320, 5)  # 06:00-22:00 local
    sched_arr = sched_dep + route.block_min
    outcome = rng.random()

    row = dict.fromkeys(HEADER, "")
    row.update(
        FlightDate=day.isoformat(),
        Reporting_Airline=code,
        DOT_ID_Reporting_Airline=dot_id,
        Flight_Number_Reporting_Airline=str(100 + seq),
        Tail_Number=f"N{rng.randrange(100, 999)}{code}",
        OriginAirportID=route.origin[0],
        Origin=route.origin[1],
        OriginCityName=route.origin[2],
        OriginState=route.origin[3],
        DestAirportID=route.dest[0],
        Dest=route.dest[1],
        DestCityName=route.dest[2],
        DestState=route.dest[3],
        CRSDepTime=_hhmm(sched_dep),
        CRSArrTime=_hhmm(sched_arr),
        CRSElapsedTime=float(route.block_min),
        Distance=route.distance,
        DistanceGroup=_distance_group(route.distance),
        Year=day.year,
        Quarter=(day.month - 1) // 3 + 1,
        Month=day.month,
        DayofMonth=day.day,
        DayOfWeek=day.isoweekday(),
    )

    if outcome < P_CANCELLED:
        row.update(Cancelled=1.0, Diverted=0.0, CancellationCode=rng.choice(CANCELLATION_CODES))
        return row

    dep_delay = max(-10.0, rng.gauss(8, 22))
    dep_time = sched_dep + dep_delay
    taxi_out = max(5.0, rng.gauss(16, 5))
    taxi_in = max(3.0, rng.gauss(8, 3))
    air_time = route.block_min - taxi_out - taxi_in + rng.gauss(0, 6)
    row.update(
        Cancelled=0.0,
        DepTime=_hhmm(int(dep_time)),
        DepDelayMinutes=round(dep_delay, 2),
        TaxiOut=round(taxi_out, 2),
        WheelsOff=_hhmm(int(dep_time + taxi_out)),
        ActualElapsedTime=round(taxi_out + air_time + taxi_in, 2),
        AirTime=round(air_time, 2),
    )

    if outcome < P_CANCELLED + P_DIVERTED:
        # Diverted: departed but never arrived at the scheduled destination.
        row.update(Diverted=1.0, WheelsOn="", TaxiIn="")
        return row

    row["Diverted"] = 0.0
    arr_delay = dep_delay + rng.gauss(0, 10)
    arr_time = sched_arr + arr_delay

    if outcome < P_CANCELLED + P_DIVERTED + P_UNKNOWN_ARRIVAL:
        # Operated, but the arrival outcome is unknown: keep departure facts,
        # drop arrival facts. Must be excluded from the on-time denominator.
        row.update(WheelsOn="", TaxiIn="")
        return row

    row.update(
        WheelsOn=_hhmm(int(arr_time - taxi_in)),
        TaxiIn=round(taxi_in, 2),
        ArrTime=_hhmm(int(arr_time)),
        ArrDelayMinutes=round(arr_delay, 2),
    )
    if arr_delay >= 15:
        causes = _split_delay(round(arr_delay, 2), rng)
        row.update(
            CarrierDelay=causes[0],
            WeatherDelay=causes[1],
            NASDelay=causes[2],
            SecurityDelay=causes[3],
            LateAircraftDelay=causes[4],
        )
    return row


def generate(out_dir: str, start: date, days: int, seed: int = 42) -> list[Path]:
    """Write one CSV per calendar month covering [start, start + days)."""
    rng = random.Random(seed)
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    written: dict[str, list[dict]] = {}

    for offset in range(days):
        day = start + timedelta(days=offset)
        for carrier in CARRIERS:
            for route in rng.sample(ROUTES, k=4):
                for seq in range(rng.randrange(1, 4)):
                    row = _flight_row(rng, day, carrier, route, seq)
                    written.setdefault(f"{day.year}-{day.month:02d}", []).append(row)

    paths = []
    for period, rows in sorted(written.items()):
        path = out / f"ontime_{period}.csv"
        with path.open("w", newline="") as fh:
            writer = csv.DictWriter(fh, fieldnames=HEADER)
            writer.writeheader()
            writer.writerows(rows)
        paths.append(path)
    return paths


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", default="data/landing")
    parser.add_argument("--start", default="2026-01-01")
    parser.add_argument("--days", type=int, default=31)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    paths = generate(args.out, date.fromisoformat(args.start), args.days, args.seed)
    for path in paths:
        print(f"wrote {path}")


if __name__ == "__main__":
    main()
