# Operations runbook

## First deploy

```bash
az deployment group create -g <rg> -f infra/main.bicep -p infra/parameters/dev.parameters.json
databricks bundle deploy -t dev
```

Then run `sql/ddl/unity_catalog.sql` in a SQL warehouse (replace the
`<storage>` placeholder with the deployed storage account) and
`sql/views/gold_views.sql` after the first gold build.

## Normal operation

1. Drop the monthly BTS-shaped CSV into the landing container.
2. Run the `airline-ops-pipeline` job (or let its schedule run).
3. Check the `data_quality` task; on failure, read
   `airline_ops.quality.results` for the failing check and row counts.

For development without real data:

```bash
python -m airline_ops.synthetic --out data/landing --days 31 --seed 42
```

## Common issues

**Silver row count higher after re-ingesting a file.**
Should not happen: dedup keeps the latest batch per flight key. If it
does, check that the re-ingested file used the same column values for the
key fields; a source system that re-numbers flights breaks the natural key.

**On-time rate above 1 or negative.**
Impossible by construction; a failing `gold_rates_in_unit_interval` check
means a hand-rolled aggregation bypassed `features.py`. Use the gold marts.

**Missing arrival outcomes.**
A small share of operated flights have no arrival record. They stay in
silver, are excluded from on-time eligibility, and show up in
`scheduled - on_time_eligible` in the marts.

**Delay causes not summing to total late minutes.**
Delay-cause minutes exist only for arrivals 15+ minutes late, per BTS
convention, and silver zeroes stray values elsewhere. Sums in gold are
minutes attributable to late arrivals only.

## Local development

```bash
pip install -e ".[dev]"
pytest          # full test suite on a local Spark session
ruff check src tests
```
