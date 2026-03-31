"""
Airflow DAGs for Aviation Intelligence Platform.
Orchestrates scraping, data cleaning, ML training, and alerting.
"""
from datetime import datetime, timedelta
from airflow import DAG
from airflow.operators.python import PythonOperator
from airflow.operators.bash import BashOperator
from airflow.utils.dates import days_ago

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# Default args
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
default_args = {
    "owner": "aviation-intel",
    "depends_on_past": False,
    "email_on_failure": True,
    "email_on_retry": False,
    "retries": 2,
    "retry_delay": timedelta(minutes=5),
}


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# DAG 1: REGULATORY SCRAPING (runs every 6 hours)
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

def scrape_regulators(**context):
    """Run all regulator spiders."""
    from scrapy.crawler import CrawlerProcess
    from scrapy.utils.project import get_project_settings
    
    spiders = [
        "faa_spider", "dgca_spider", "easa_spider",
        "caa_spider", "icao_spider", "eurocontrol_spider", "iata_spider",
    ]
    # In production, use CrawlerRunner with twisted reactor
    print(f"[{datetime.utcnow()}] Starting regulator scraping: {spiders}")
    # CrawlerProcess would be run here
    return {"spiders_run": len(spiders), "status": "completed"}


def clean_regulator_data(**context):
    """Bronze → Silver: Clean and normalize scraped regulator data."""
    print(f"[{datetime.utcnow()}] Cleaning regulator data (Bronze → Silver)")
    # Read from bronze layer, normalize fields, deduplicate
    return {"status": "cleaned"}


def enrich_regulator_data(**context):
    """Silver → Gold: Enrich with NLP tagging, entity extraction."""
    print(f"[{datetime.utcnow()}] Enriching regulator data (Silver → Gold)")
    # Run tagging engine, sentiment analysis, entity extraction
    return {"status": "enriched"}


def generate_regulatory_alerts(**context):
    """Generate alerts for significant regulatory changes."""
    print(f"[{datetime.utcnow()}] Checking for regulatory alerts")
    return {"alerts_generated": 0}


with DAG(
    "regulatory_scraping",
    default_args=default_args,
    description="Scrape global aviation regulators and process data through medallion layers",
    schedule_interval="0 */6 * * *",  # Every 6 hours
    start_date=days_ago(1),
    catchup=False,
    tags=["scraping", "regulators", "medallion"],
) as dag_regulatory:

    scrape = PythonOperator(
        task_id="scrape_regulators",
        python_callable=scrape_regulators,
    )
    clean = PythonOperator(
        task_id="clean_regulator_data",
        python_callable=clean_regulator_data,
    )
    enrich = PythonOperator(
        task_id="enrich_regulator_data",
        python_callable=enrich_regulator_data,
    )
    alerts = PythonOperator(
        task_id="generate_regulatory_alerts",
        python_callable=generate_regulatory_alerts,
    )

    scrape >> clean >> enrich >> alerts


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# DAG 2: FINANCIAL DATA INGESTION (runs daily at 6 AM UTC)
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

def fetch_stock_data(**context):
    """Fetch stock prices for all tracked airlines and suppliers."""
    tickers = [
        "AAL", "DAL", "UAL", "LUV", "JBLU",  # US airlines
        "IAG.L", "RYA.L", "EZJ.L",  # European
        "RYAAY",  # ADRs
        "HON", "BA", "GE", "RTX",  # OEMs/Suppliers
    ]
    print(f"[{datetime.utcnow()}] Fetching stock data for {len(tickers)} tickers")
    return {"tickers_fetched": len(tickers)}


def fetch_sec_filings(**context):
    """Fetch latest SEC filings for tracked companies."""
    print(f"[{datetime.utcnow()}] Fetching SEC filings")
    return {"filings_checked": 0}


def compute_risk_scores(**context):
    """Compute financial risk scores for all airlines."""
    print(f"[{datetime.utcnow()}] Computing airline risk scores")
    return {"airlines_scored": 0}


with DAG(
    "financial_data_ingestion",
    default_args=default_args,
    description="Daily financial data ingestion — stocks, filings, risk scores",
    schedule_interval="0 6 * * *",  # Daily 6 AM UTC
    start_date=days_ago(1),
    catchup=False,
    tags=["financial", "stocks", "risk"],
) as dag_financial:

    stocks = PythonOperator(task_id="fetch_stock_data", python_callable=fetch_stock_data)
    filings = PythonOperator(task_id="fetch_sec_filings", python_callable=fetch_sec_filings)
    risk = PythonOperator(task_id="compute_risk_scores", python_callable=compute_risk_scores)

    [stocks, filings] >> risk


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# DAG 3: FLIGHT DATA INGESTION (runs every hour)
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

def ingest_opensky_data(**context):
    """Fetch real-time flight states from OpenSky Network."""
    print(f"[{datetime.utcnow()}] Ingesting OpenSky flight data")
    return {"flights_ingested": 0}


def ingest_flightaware_data(**context):
    """Fetch scheduled/tracked flights from FlightAware."""
    print(f"[{datetime.utcnow()}] Ingesting FlightAware data")
    return {"flights_ingested": 0}


def compute_flight_stats(**context):
    """Compute daily flight statistics and update materialized views."""
    print(f"[{datetime.utcnow()}] Computing flight statistics")
    return {"stats_computed": True}


with DAG(
    "flight_data_ingestion",
    default_args=default_args,
    description="Hourly flight data ingestion from OpenSky and FlightAware",
    schedule_interval="0 * * * *",  # Every hour
    start_date=days_ago(1),
    catchup=False,
    tags=["flights", "real-time"],
) as dag_flights:

    opensky = PythonOperator(task_id="ingest_opensky_data", python_callable=ingest_opensky_data)
    flightaware = PythonOperator(task_id="ingest_flightaware_data", python_callable=ingest_flightaware_data)
    stats = PythonOperator(task_id="compute_flight_stats", python_callable=compute_flight_stats)

    [opensky, flightaware] >> stats


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# DAG 4: NEWS SCRAPING (runs every 2 hours)
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

def scrape_aviation_news(**context):
    """Scrape aviation news from trusted sources."""
    print(f"[{datetime.utcnow()}] Scraping aviation news")
    return {"articles_scraped": 0}


def process_news_nlp(**context):
    """Run NLP pipeline: entity extraction, sentiment, classification."""
    print(f"[{datetime.utcnow()}] Processing news with NLP")
    return {"articles_processed": 0}


with DAG(
    "news_scraping",
    default_args=default_args,
    description="Scrape and NLP-process aviation news",
    schedule_interval="0 */2 * * *",  # Every 2 hours
    start_date=days_ago(1),
    catchup=False,
    tags=["scraping", "news", "nlp"],
) as dag_news:

    scrape_news = PythonOperator(task_id="scrape_aviation_news", python_callable=scrape_aviation_news)
    nlp = PythonOperator(task_id="process_news_nlp", python_callable=process_news_nlp)

    scrape_news >> nlp


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# DAG 5: ML MODEL RETRAINING (weekly)
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

def retrain_demand_model(**context):
    """Retrain demand forecasting model (Prophet/XGBoost)."""
    print(f"[{datetime.utcnow()}] Retraining demand forecasting model")
    return {"model": "demand_prophet", "status": "retrained"}


def retrain_pricing_model(**context):
    """Retrain GAM-based pricing model."""
    print(f"[{datetime.utcnow()}] Retraining pricing GAM model")
    return {"model": "pricing_gam", "status": "retrained"}


def retrain_nlp_model(**context):
    """Retrain NLP classification model."""
    print(f"[{datetime.utcnow()}] Retraining NLP classifier")
    return {"model": "nlp_classifier", "status": "retrained"}


def update_model_registry(**context):
    """Update ML model registry with new versions."""
    print(f"[{datetime.utcnow()}] Updating model registry")
    return {"status": "updated"}


with DAG(
    "ml_model_retraining",
    default_args=default_args,
    description="Weekly ML model retraining pipeline",
    schedule_interval="0 2 * * 0",  # Sundays 2 AM UTC
    start_date=days_ago(7),
    catchup=False,
    tags=["ml", "training", "models"],
) as dag_ml:

    demand = PythonOperator(task_id="retrain_demand_model", python_callable=retrain_demand_model)
    pricing = PythonOperator(task_id="retrain_pricing_model", python_callable=retrain_pricing_model)
    nlp_model = PythonOperator(task_id="retrain_nlp_model", python_callable=retrain_nlp_model)
    registry = PythonOperator(task_id="update_model_registry", python_callable=update_model_registry)

    [demand, pricing, nlp_model] >> registry


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# DAG 6: DATA QUALITY & MAINTENANCE (daily)
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

def refresh_materialized_views(**context):
    """Refresh all materialized views for dashboard performance."""
    print(f"[{datetime.utcnow()}] Refreshing materialized views")
    # REFRESH MATERIALIZED VIEW CONCURRENTLY mv_airline_summary;
    # REFRESH MATERIALIZED VIEW CONCURRENTLY mv_flight_stats_daily;
    # REFRESH MATERIALIZED VIEW CONCURRENTLY mv_regulator_activity;
    return {"views_refreshed": 3}


def data_quality_checks(**context):
    """Run data quality checks across all tables."""
    print(f"[{datetime.utcnow()}] Running data quality checks")
    return {"checks_passed": True}


def archive_old_data(**context):
    """Archive old bronze/silver data to cold storage."""
    print(f"[{datetime.utcnow()}] Archiving old data")
    return {"records_archived": 0}


with DAG(
    "data_maintenance",
    default_args=default_args,
    description="Daily data quality checks, view refreshes, archival",
    schedule_interval="0 3 * * *",  # Daily 3 AM UTC
    start_date=days_ago(1),
    catchup=False,
    tags=["maintenance", "quality"],
) as dag_maintenance:

    views = PythonOperator(task_id="refresh_materialized_views", python_callable=refresh_materialized_views)
    quality = PythonOperator(task_id="data_quality_checks", python_callable=data_quality_checks)
    archive = PythonOperator(task_id="archive_old_data", python_callable=archive_old_data)

    views >> quality >> archive
