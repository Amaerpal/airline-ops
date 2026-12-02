# Databricks notebook source
# MAGIC %md
# MAGIC # 01 - Bronze ingest
# MAGIC Ingest the landing CSVs into the append-only bronze dataset with batch
# MAGIC lineage. One job run = one batch id shared across files.

# COMMAND ----------
dbutils.widgets.text("landing_path", "/Volumes/main/airline_ops/landing")
dbutils.widgets.text("lakehouse_root", "/Volumes/main/airline_ops/lakehouse")
dbutils.widgets.text("batch_id", "")

landing_path = dbutils.widgets.get("landing_path")
lakehouse_root = dbutils.widgets.get("lakehouse_root")
batch_id = dbutils.widgets.get("batch_id") or None

# COMMAND ----------
from airline_ops.bronze import ingest_csv
from airline_ops.config import LakehouseConfig

config = LakehouseConfig(root=lakehouse_root)

files = [f.path for f in dbutils.fs.ls(landing_path) if f.name.endswith(".csv")]
assert files, f"no landing CSVs found under {landing_path}"

for path in files:
    ingest_csv(spark, config, path, batch_id=batch_id)
    print(f"ingested {path}")

# COMMAND ----------
display(spark.read.parquet(config.bronze).groupBy("ingest_batch_id").count())
