# Airline Operations Lakehouse

An end-to-end data engineering project that models US airline on-time
operations as a medallion lakehouse on Azure Databricks: PySpark for
bronze/silver/gold transformations, SQL for the warehouse contract, Delta
Lake for storage, a Databricks Asset Bundle for orchestration, Bicep for
infrastructure, and a Power BI semantic model on top.

The input contract is the US Bureau of Transportation Statistics (BTS)
**Reporting Carrier On-Time Performance** table. Every dataset in this repo
is synthetic: `src/airline_ops/synthetic.py` generates deterministic,
BTS-shaped sample data for development, demos and tests. No real passenger
or operational data is included.

## Architecture

```
Landing (CSV)  -->  Bronze (raw, append-only)  -->  Silver (conformed flights)
                                                    |
                                              Gold (star schema + marts)
                                                    |
                                              Power BI (semantic model)
```

- **Bronze**: schema-enforced ingestion of BTS on-time CSVs with batch
  lineage (source file, ingest timestamp, batch id). Append-only.
- **Silver**: one row per flight. Type normalization, HHMM clock parsing,
  and deduplication on the flight natural key, keeping the latest ingest
  batch so re-ingesting a file is idempotent.
- **Gold**: `fact_flights`, `dim_airport`, `dim_carrier`, `dim_date` and
  pre-aggregated marts (carrier-daily, route-monthly) powering dashboards.
- **Quality**: explicit data-quality checks run as a pipeline stage and
  written to a results table.

## Headline metric definitions

- **On-time rate**: share of flights with `ArrDelayMinutes < 15` among
  flights that actually operated (not cancelled, not diverted) and have a
  known arrival outcome. Cancelled and diverted flights are never in this
  denominator.
- **Cancellation rate** and **diversion rate** are reported separately,
  each over all scheduled flights.

These follow the BTS convention that delay-cause minutes
(carrier/weather/NAS/security/late aircraft) are only populated for
flights arriving 15+ minutes late.

## Repository layout

| Path | Contents |
| --- | --- |
| `src/airline_ops/` | PySpark library: config, schemas, bronze, silver, features, gold, quality, io, synthetic data |
| `notebooks/` | Databricks notebooks (01 bronze, 02 silver, 03 gold, 04 quality) |
| `sql/` | Unity Catalog DDL and gold SQL views |
| `infra/` | Bicep: ADLS Gen2, Key Vault, Databricks workspace |
| `databricks.yml` | Databricks Asset Bundle job definition |
| `powerbi/` | Semantic model notes and DAX measures |
| `tests/` | pytest suite (runs locally on PySpark) |
| `docs/` | Architecture, data dictionary, operations runbook |

## Quickstart (local)

```bash
pip install -e ".[dev]"
pytest                 # 20 tests, runs on a local Spark session
ruff check src tests   # lint
python -m airline_ops.synthetic --out data/landing --seed 42   # sample CSVs
```

## Deploy (Azure Databricks)

See `docs/operations.md`. In short: deploy `infra/main.bicep`, then
`databricks bundle deploy -t dev` and run the `airline-ops-pipeline` job.

## License

MIT. Synthetic data only; BTS field names follow the public data dictionary.
