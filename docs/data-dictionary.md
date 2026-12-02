# Data dictionary

Field definitions follow the BTS Reporting Carrier On-Time Performance
table. Bronze keeps BTS names; silver renames to snake_case as below.

## Key fields (bronze -> silver)

| Bronze (BTS) | Silver | Meaning |
| --- | --- | --- |
| FlightDate | flight_date | Scheduled departure date (local, origin airport) |
| Reporting_Airline | reporting_airline | Carrier code |
| Flight_Number_Reporting_Airline | flight_number | Marketing flight number |
| OriginAirportID / DestAirportID | origin_airport_id / dest_airport_id | Stable BTS airport ids (dimension keys) |
| Origin / Dest | origin / dest | Airport IATA codes (attributes, not keys) |
| CRSDepTime / CRSArrTime | crs_dep_time / crs_arr_time | Scheduled local times, HHMM |
| DepTime / ArrTime | dep_time / arr_time | Actual local times, HHMM; null when cancelled |
| DepDelayMinutes / ArrDelayMinutes | dep_delay_minutes / arr_delay_minutes | Minutes vs schedule (early is negative) |
| Cancelled / Diverted | cancelled / diverted | 0/1 in bronze, boolean in silver |
| CancellationCode | cancellation_code | A carrier, B weather, C NAS, D security |
| TaxiOut / TaxiIn | taxi_out / taxi_in | Minutes |
| AirTime | air_time | Wheels-off to wheels-on, minutes |
| Distance / DistanceGroup | distance / distance_group | Miles; group = 250-mile bands |
| CarrierDelay ... LateAircraftDelay | carrier_delay ... late_aircraft_delay | Delay-cause minutes; only populated when arr_delay_minutes >= 15 |

## Derived fields (silver/gold)

| Field | Definition |
| --- | --- |
| crs_dep_time_min etc. | HHMM parsed to minutes after midnight (null stays null) |
| route_id | `{origin_airport_id}-{dest_airport_id}`, direction-aware |
| operated | not cancelled and not diverted |
| on_time_eligible | operated and arr_delay_minutes is known |
| is_on_time | arr_delay_minutes < 15 (null unless eligible) |
| dep_delay_bucket | early / 0-14 / 15-59 / 60+ / unknown |

## Gold aggregates

agg_carrier_daily and agg_route_monthly carry: scheduled_flights,
operated_flights, cancelled_flights, diverted_flights,
on_time_eligible_flights, on_time_flights, on_time_rate,
cancellation_rate, diversion_rate, avg_dep_delay_min, avg_arr_delay_min,
avg_taxi_out_min and summed delay-cause minutes.

Rates are ratios in [0, 1]. The on-time denominator is
on_time_eligible_flights; cancellations and diversions are never folded
into it.
