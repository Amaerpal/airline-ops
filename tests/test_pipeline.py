"""End-to-end: synthetic CSV -> bronze -> silver -> gold -> quality."""

from datetime import date

from airline_ops.bronze import ingest_csv
from airline_ops.config import LakehouseConfig
from airline_ops.gold import build_gold
from airline_ops.io import read_table
from airline_ops.quality import blocking_failures, run_quality
from airline_ops.silver import build_silver
from airline_ops.synthetic import generate


def test_full_pipeline_round_trip(spark, tmp_path):
    (landing,) = generate(str(tmp_path / "landing"), date(2026, 1, 1), 10, seed=3)
    config = LakehouseConfig(root=str(tmp_path / "lakehouse"))

    ingest_csv(spark, config, str(landing), batch_id="e2e-b1")
    silver = build_silver(spark, config)
    assert silver.count() > 0

    tables = build_gold(spark, config)
    assert tables["fact_flights"].count() == silver.count()

    results = run_quality(spark, config)
    assert blocking_failures(results) == []


def test_reingest_same_file_is_idempotent(spark, tmp_path):
    (landing,) = generate(str(tmp_path / "landing"), date(2026, 1, 1), 5, seed=9)
    config = LakehouseConfig(root=str(tmp_path / "lakehouse"))

    ingest_csv(spark, config, str(landing), batch_id="b1")
    first = build_silver(spark, config).count()

    ingest_csv(spark, config, str(landing), batch_id="b2")  # same file again
    silver = build_silver(spark, config)
    assert silver.count() == first
    bronze = read_table(spark, config.bronze)
    assert bronze.count() == 2 * first  # bronze is append-only
