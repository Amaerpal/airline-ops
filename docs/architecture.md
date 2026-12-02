# Architecture

## Overview

A medallion lakehouse for US airline on-time operations. The input
contract is the BTS Reporting Carrier On-Time Performance table (public
data dictionary: https://www.transtats.bts.gov/Fields.asp?gnoyr_VQ=FGJ);
this repo ships a deterministic synthetic generator that produces files in
exactly that shape, so the whole pipeline is runnable without real data.

```
BTS-shaped CSVs (landing)
        |
        v
  BRONZE  ontime          raw records + lineage (batch id, ts, file)
        |
        v
  SILVER  flights         conformed, typed, deduplicated, one row per flight
        |
        v
  GOLD    dim_airport / dim_carrier / dim_date / fact_flights
          agg_carrier_daily / agg_route_monthly
        |
        v
  QUALITY results         blocking checks, written per run
        |
        v
  Power BI semantic model (powerbi/)
```

## Layer contracts

**Bronze** is append-only and never transforms business values. Every
record carries `ingest_batch_id`, `ingest_ts` and `source_file`, so any
downstream row traces back to the file and run that produced it.

**Silver** owns conformance: snake_case names, typed columns, HHMM clock
fields parsed to minutes after midnight, boolean cancelled/diverted flags,
and delay-cause minutes zeroed outside the BTS rule (populated only for
arrivals 15+ minutes late). Deduplication keeps the latest ingest batch
per flight natural key (`flight_date`, `reporting_airline`,
`flight_number`, `origin_airport_id`, `dest_airport_id`, `crs_dep_time`),
which makes re-ingesting a file a no-op.

**Gold** owns the metric contract. All KPIs are derived once, in
`features.py`, and gold aggregations never re-derive eligibility:

* `operated` = not cancelled and not diverted
* `on_time_eligible` = operated and arrival outcome is known
* `on_time_rate` = share of `arr_delay_minutes < 15` among eligible
* `cancellation_rate`, `diversion_rate` = each over all scheduled flights

Airport identity uses the stable BTS airport id; codes and city names are
attributes of the id and the dimension keeps the newest label seen.

**Quality** is a pipeline stage, not an afterthought: checks on silver
(uniqueness, flag validity, cancelled-flight times, non-negative measures)
and gold (rates within [0, 1], referential integrity to dim_airport) write
a results row each and fail the job when any blocking check fails.

## Orchestration

`databricks.yml` defines one job, `airline-ops-pipeline`:
bronze_ingest -> silver_cleanse -> gold_metrics -> data_quality.
Silver and gold rebuilds are full refreshes over their partitions; with
the synthetic dataset scale this is simpler and safer than incremental
merge logic.

## Infrastructure

`infra/main.bicep` deploys ADLS Gen2 (landing and lakehouse containers),
Key Vault and a premium Databricks workspace. Unity Catalog DDL in
`sql/ddl/unity_catalog.sql` maps external Delta tables over the lakehouse
container.
