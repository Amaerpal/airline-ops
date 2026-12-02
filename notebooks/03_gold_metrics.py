# Databricks notebook source
# MAGIC %md
# MAGIC # 03 - Gold star schema and KPI marts
# MAGIC Builds dim_airport, dim_carrier, dim_date, fact_flights,
# MAGIC agg_carrier_daily and agg_route_monthly from silver. On-time rate is
# MAGIC computed over operated flights with a known arrival outcome;
# MAGIC cancellations and diversions are reported separately.

# COMMAND ----------
dbutils.widgets.text("lakehouse_root", "/Volumes/main/airline_ops/lakehouse")
lakehouse_root = dbutils.widgets.get("lakehouse_root")

# COMMAND ----------
from airline_ops.config import LakehouseConfig
from airline_ops.gold import build_gold

config = LakehouseConfig(root=lakehouse_root)
tables = build_gold(spark, config)
for name, df in tables.items():
    print(f"{name}: {df.count()} rows")

# COMMAND ----------
display(tables["agg_carrier_daily"].orderBy("flight_date"))
