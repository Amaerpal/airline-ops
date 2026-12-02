-- Unity Catalog DDL for the airline operations lakehouse.
-- Run once per environment after the catalog and external location exist.
-- Tables are external Delta tables over the ADLS lakehouse container.

CREATE SCHEMA IF NOT EXISTS airline_ops.bronze;
CREATE SCHEMA IF NOT EXISTS airline_ops.silver;
CREATE SCHEMA IF NOT EXISTS airline_ops.gold;
CREATE SCHEMA IF NOT EXISTS airline_ops.quality;

CREATE TABLE IF NOT EXISTS airline_ops.bronze.ontime (
  flight_date DATE NOT NULL,
  reporting_airline STRING NOT NULL,
  dot_id_reporting_airline INT,
  flight_number STRING NOT NULL,
  tail_number STRING,
  origin_airport_id INT NOT NULL,
  origin STRING NOT NULL,
  origin_city_name STRING,
  origin_state STRING,
  dest_airport_id INT NOT NULL,
  dest STRING NOT NULL,
  dest_city_name STRING,
  dest_state STRING,
  crs_dep_time INT NOT NULL,
  dep_time INT,
  dep_delay_minutes DOUBLE,
  taxi_out DOUBLE,
  wheels_off INT,
  wheels_on INT,
  taxi_in DOUBLE,
  crs_arr_time INT NOT NULL,
  arr_time INT,
  arr_delay_minutes DOUBLE,
  cancelled DOUBLE NOT NULL,
  cancellation_code STRING,
  diverted DOUBLE NOT NULL,
  crs_elapsed_time DOUBLE,
  actual_elapsed_time DOUBLE,
  air_time DOUBLE,
  distance DOUBLE,
  distance_group INT,
  carrier_delay DOUBLE,
  weather_delay DOUBLE,
  nas_delay DOUBLE,
  security_delay DOUBLE,
  late_aircraft_delay DOUBLE,
  year INT NOT NULL,
  quarter INT NOT NULL,
  month INT NOT NULL,
  day_of_month INT NOT NULL,
  day_of_week INT NOT NULL,
  ingest_batch_id STRING NOT NULL,
  ingest_ts TIMESTAMP NOT NULL,
  source_file STRING NOT NULL
)
USING DELTA
PARTITIONED BY (year, month)
LOCATION 'abfss://lakehouse@<storage>.dfs.core.windows.net/bronze/ontime';

CREATE TABLE IF NOT EXISTS airline_ops.silver.flights (
  flight_date DATE NOT NULL,
  reporting_airline STRING NOT NULL,
  dot_id_reporting_airline INT,
  flight_number STRING NOT NULL,
  tail_number STRING,
  origin_airport_id INT NOT NULL,
  origin STRING NOT NULL,
  origin_city_name STRING,
  origin_state STRING,
  dest_airport_id INT NOT NULL,
  dest STRING NOT NULL,
  dest_city_name STRING,
  dest_state STRING,
  crs_dep_time INT NOT NULL,
  crs_dep_time_min INT,
  dep_time INT,
  dep_time_min INT,
  dep_delay_minutes DOUBLE,
  taxi_out DOUBLE,
  wheels_off INT,
  wheels_on INT,
  taxi_in DOUBLE,
  crs_arr_time INT NOT NULL,
  crs_arr_time_min INT,
  arr_time INT,
  arr_time_min INT,
  arr_delay_minutes DOUBLE,
  cancelled BOOLEAN NOT NULL,
  cancellation_code STRING,
  diverted BOOLEAN NOT NULL,
  crs_elapsed_time DOUBLE,
  actual_elapsed_time DOUBLE,
  air_time DOUBLE,
  distance DOUBLE,
  distance_group INT,
  carrier_delay DOUBLE,
  weather_delay DOUBLE,
  nas_delay DOUBLE,
  security_delay DOUBLE,
  late_aircraft_delay DOUBLE,
  ingest_batch_id STRING NOT NULL,
  ingest_ts TIMESTAMP NOT NULL,
  source_file STRING NOT NULL
)
USING DELTA
PARTITIONED BY (year, month)
LOCATION 'abfss://lakehouse@<storage>.dfs.core.windows.net/silver/flights';

CREATE TABLE IF NOT EXISTS airline_ops.quality.results (
  check STRING NOT NULL,
  dataset STRING NOT NULL,
  passed BOOLEAN NOT NULL,
  failing_rows BIGINT NOT NULL,
  detail STRING
)
USING DELTA
LOCATION 'abfss://lakehouse@<storage>.dfs.core.windows.net/quality/results';
