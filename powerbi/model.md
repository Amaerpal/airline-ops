# Power BI semantic model

Star schema over the gold Delta tables, connected through a DirectQuery
(or Import) dataset pointing at the Databricks SQL warehouse.

## Tables and relationships

| Table | Type | Key |
| --- | --- | --- |
| fact_flights | Fact | one row per scheduled flight leg |
| dim_date | Dimension | flight_date (1 -> many fact_flights.flight_date) |
| dim_carrier | Dimension | carrier_code (1 -> many fact_flights.reporting_airline) |
| dim_airport (Origin) | Dimension, role-playing | airport_id (1 -> many fact_flights.origin_airport_id) |
| dim_airport (Destination) | Dimension, role-playing | airport_id (1 -> many fact_flights.dest_airport_id) |

Both airport relationships come from the same physical dimension; mark one
inactive and activate it in measures with USERELATIONSHIP where needed, or
import dim_airport twice (this model imports it twice: Origin Airport,
Destination Airport).

For aggregated dashboards, prefer agg_carrier_daily and agg_route_monthly
over re-aggregating fact_flights; the marts already carry the metric
contract.

## Metric contract (do not re-derive in reports)

* **On-time rate** = on_time_flights / on_time_eligible_flights, where
  eligible means operated (not cancelled, not diverted) and the arrival
  outcome is known. BTS threshold: arrival delay < 15 minutes.
* **Cancellation rate** = cancelled_flights / scheduled_flights.
* **Diversion rate** = diverted_flights / scheduled_flights.
* Delay-cause minutes only exist for flights 15+ minutes late; never
  average them over all flights.

## Suggested report pages

1. Network overview: daily on-time / cancellation / diversion trend by carrier.
2. Route performance: route-monthly KPI heatmap, origin -> destination.
3. Delay anatomy: stacked delay-cause minutes, taxi-out vs air time.
