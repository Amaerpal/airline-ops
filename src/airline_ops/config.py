"""Pipeline configuration.

Everything is driven by a single LakehouseConfig so the same code runs
locally (unit tests, synthetic data), on Databricks via the Asset Bundle,
and in CI without code changes.
"""

from dataclasses import dataclass, field
import os


@dataclass
class LakehouseConfig:
    """Filesystem/table layout for one environment.

    root is the base path of the lakehouse. Locally it is an ordinary
    directory; on Databricks it is typically an ADLS mount or a Unity
    Catalog volume path such as /Volumes/main/airline_ops/landing.
    """

    root: str = field(default_factory=lambda: os.environ.get("LAKEHOUSE_ROOT", "data"))
    catalog: str = field(default_factory=lambda: os.environ.get("LAKEHOUSE_CATALOG", "airline_ops"))

    @property
    def landing(self) -> str:
        return f"{self.root}/landing"

    @property
    def bronze(self) -> str:
        return f"{self.root}/bronze/ontime"

    @property
    def silver(self) -> str:
        return f"{self.root}/silver/flights"

    @property
    def gold(self) -> str:
        return f"{self.root}/gold"

    @property
    def quality(self) -> str:
        return f"{self.root}/quality/results"

    def gold_table_path(self, table: str) -> str:
        return f"{self.gold}/{table}"
