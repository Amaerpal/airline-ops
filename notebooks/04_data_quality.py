# Databricks notebook source
# MAGIC %md
# MAGIC # 04 - Data quality gate
# MAGIC Runs the blocking quality checks against silver and gold, appends the
# MAGIC results to the quality table, and fails the job on any violation.

# COMMAND ----------
dbutils.widgets.text("lakehouse_root", "/Volumes/main/airline_ops/lakehouse")
lakehouse_root = dbutils.widgets.get("lakehouse_root")

# COMMAND ----------
from airline_ops.config import LakehouseConfig
from airline_ops.quality import blocking_failures, run_quality

config = LakehouseConfig(root=lakehouse_root)
results = run_quality(spark, config)
for r in results:
    print(f"{'PASS' if r.passed else 'FAIL'}  {r.check}: {r.failing_rows} failing rows")

failures = blocking_failures(results)
assert not failures, f"quality gate failed: {[f.check for f in failures]}"
