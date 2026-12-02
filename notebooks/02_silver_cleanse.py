# Databricks notebook source
# MAGIC %md
# MAGIC # 02 - Silver conformance
# MAGIC Rebuild the silver flights dataset: snake_case, typed columns, parsed
# MAGIC clock fields, boolean flags, deduplicated on the flight natural key.
# MAGIC Re-ingesting a file is idempotent by construction.

# COMMAND ----------
dbutils.widgets.text("lakehouse_root", "/Volumes/main/airline_ops/lakehouse")
lakehouse_root = dbutils.widgets.get("lakehouse_root")

# COMMAND ----------
from airline_ops.config import LakehouseConfig
from airline_ops.silver import build_silver

config = LakehouseConfig(root=lakehouse_root)
silver = build_silver(spark, config)
print(f"silver rows: {silver.count()}")

# COMMAND ----------
display(silver.groupBy("cancelled", "diverted").count())
