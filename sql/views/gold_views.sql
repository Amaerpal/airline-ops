-- Gold SQL contract for analysts and BI tools.
-- These views sit over the gold Delta tables and carry the metric
-- definitions, so a dashboard can never re-derive them differently.

CREATE OR REPLACE VIEW airline_ops.gold.v_carrier_daily_kpis AS
SELECT
  flight_date,
  reporting_airline,
  scheduled_flights,
  operated_flights,
  cancelled_flights,
  diverted_flights,
  on_time_eligible_flights,
  on_time_flights,
  on_time_rate,          -- share of arrivals < 15 min late among eligible flights
  cancellation_rate,     -- cancelled over all scheduled flights
  diversion_rate,        -- diverted over all scheduled flights
  avg_dep_delay_min,
  avg_arr_delay_min,
  avg_taxi_out_min
FROM airline_ops.gold.agg_carrier_daily;

CREATE OR REPLACE VIEW airline_ops.gold.v_route_monthly_kpis AS
SELECT
  year,
  month,
  route_id,
  o.airport_code AS origin,
  d.airport_code AS dest,
  scheduled_flights,
  on_time_rate,
  cancellation_rate,
  diversion_rate,
  avg_arr_delay_min,
  carrier_delay_min,
  weather_delay_min,
  nas_delay_min,
  security_delay_min,
  late_aircraft_delay_min
FROM airline_ops.gold.agg_route_monthly r
JOIN airline_ops.gold.dim_airport o ON r.origin_airport_id = o.airport_id
JOIN airline_ops.gold.dim_airport d ON r.dest_airport_id = d.airport_id;

CREATE OR REPLACE VIEW airline_ops.gold.v_delay_cause_share AS
-- Share of total delay minutes by cause, per carrier per month.
SELECT
  year(flight_date) AS year,
  month(flight_date) AS month,
  reporting_airline,
  carrier_delay_min,
  weather_delay_min,
  nas_delay_min,
  security_delay_min,
  late_aircraft_delay_min,
  carrier_delay_min + weather_delay_min + nas_delay_min
    + security_delay_min + late_aircraft_delay_min AS total_delay_min
FROM airline_ops.gold.agg_carrier_daily;
