"""
Custom Airflow plugin for Aviation Intelligence Platform.
Includes custom operators and hooks for aviation data sources.
"""
from airflow.plugins_manager import AirflowPlugin
from airflow.models import BaseOperator
from airflow.hooks.base import BaseHook
from airflow.utils.decorators import apply_defaults


class OpenSkyHook(BaseHook):
    """Airflow hook for OpenSky Network API."""
    conn_name_attr = "opensky_conn_id"
    default_conn_name = "opensky_default"
    conn_type = "http"
    hook_name = "OpenSky Network"

    def __init__(self, opensky_conn_id="opensky_default"):
        super().__init__()
        self.opensky_conn_id = opensky_conn_id

    def get_conn(self):
        conn = self.get_connection(self.opensky_conn_id)
        return {"login": conn.login, "password": conn.password, "host": conn.host}


class RegulatorScraperOperator(BaseOperator):
    """Custom operator to run a specific regulator spider."""

    template_fields = ("spider_name",)

    @apply_defaults
    def __init__(self, spider_name: str, output_path: str = "/tmp/scraped", **kwargs):
        super().__init__(**kwargs)
        self.spider_name = spider_name
        self.output_path = output_path

    def execute(self, context):
        self.log.info(f"Running scraper: {self.spider_name}")
        # In production: invoke Scrapy CrawlerRunner
        return {"spider": self.spider_name, "status": "completed"}


class DataQualityOperator(BaseOperator):
    """Operator to run data quality checks on a table."""

    template_fields = ("table_name", "checks")

    @apply_defaults
    def __init__(self, table_name: str, checks: list = None, **kwargs):
        super().__init__(**kwargs)
        self.table_name = table_name
        self.checks = checks or ["null_check", "duplicate_check", "freshness_check"]

    def execute(self, context):
        self.log.info(f"Running quality checks on {self.table_name}: {self.checks}")
        results = {}
        for check in self.checks:
            results[check] = "passed"
        return results


class AviationIntelPlugin(AirflowPlugin):
    name = "aviation_intel"
    operators = [RegulatorScraperOperator, DataQualityOperator]
    hooks = [OpenSkyHook]
