"""
Regulatory scraper — Scrapy + Playwright based scrapers for global aviation regulators.
Supports FAA, DGCA, EASA, CAA, CAAC, CAAS, GCAA, ICAO, IATA, Eurocontrol.
"""
import scrapy
from scrapy import Spider, Request
from datetime import datetime
import json
import hashlib


class BaseRegulatorSpider(Spider):
    """Base class for all regulator spiders."""
    
    custom_settings = {
        "ROBOTSTXT_OBEY": True,
        "CONCURRENT_REQUESTS": 2,
        "DOWNLOAD_DELAY": 2,
        "USER_AGENT": "AviationIntelBot/1.0 (Research; Contact: admin@aviation-intel.com)",
        "FEEDS": {
            "output/%(name)s_%(time)s.jsonl": {"format": "jsonlines"},
        },
        "LOG_LEVEL": "INFO",
    }

    def _build_item(self, title, url, doc_type, published_date=None, summary=None, text=None):
        return {
            "regulator": self.name.replace("_spider", "").upper(),
            "title": title,
            "source_url": url,
            "document_type": doc_type,
            "published_date": published_date,
            "summary": summary,
            "full_text": text,
            "scraped_at": datetime.utcnow().isoformat(),
            "content_hash": hashlib.sha256((title or "" + url or "").encode()).hexdigest(),
            "data_tier": "bronze",
        }


class FAASpider(BaseRegulatorSpider):
    """Scrape FAA Notices, Airworthiness Directives, Advisory Circulars."""
    name = "faa_spider"
    allowed_domains = ["faa.gov"]
    start_urls = [
        "https://www.faa.gov/regulations_policies/advisory_circulars",
        "https://www.faa.gov/regulations_policies/airworthiness_directives",
    ]

    def parse(self, response):
        for item in response.css("div.view-content .views-row"):
            title = item.css("span.field-content a::text").get("").strip()
            link = item.css("span.field-content a::attr(href)").get()
            date_str = item.css("span.date-display-single::text").get()

            if title and link:
                full_url = response.urljoin(link)
                yield self._build_item(
                    title=title,
                    url=full_url,
                    doc_type="advisory_circular" if "advisory" in response.url else "airworthiness_directive",
                    published_date=date_str,
                )

        # Pagination
        next_page = response.css("li.pager-next a::attr(href)").get()
        if next_page:
            yield response.follow(next_page, self.parse)


class DGCASpider(BaseRegulatorSpider):
    """Scrape DGCA India circulars and safety notices."""
    name = "dgca_spider"
    allowed_domains = ["dgca.gov.in"]
    start_urls = [
        "https://www.dgca.gov.in/digigov-portal/?page=jsp/dgca/InventoryList/regulationGuidance/Circular.html",
    ]

    def parse(self, response):
        for row in response.css("table.table tbody tr"):
            cells = row.css("td")
            if len(cells) >= 3:
                title = cells[1].css("a::text").get("").strip()
                link = cells[1].css("a::attr(href)").get()
                date_str = cells[0].css("::text").get("").strip()

                if title and link:
                    yield self._build_item(
                        title=title,
                        url=response.urljoin(link),
                        doc_type="circular",
                        published_date=date_str,
                    )


class EASASpider(BaseRegulatorSpider):
    """Scrape EASA Safety Information Bulletins and regulations."""
    name = "easa_spider"
    allowed_domains = ["easa.europa.eu"]
    start_urls = [
        "https://www.easa.europa.eu/en/document-library/safety-information-bulletins",
    ]

    def parse(self, response):
        for item in response.css("article.node--type-document"):
            title = item.css("h2 a::text").get("").strip()
            link = item.css("h2 a::attr(href)").get()
            date_str = item.css("time::attr(datetime)").get()

            if title and link:
                yield self._build_item(
                    title=title,
                    url=response.urljoin(link),
                    doc_type="safety_bulletin",
                    published_date=date_str,
                )

        next_link = response.css("a[rel='next']::attr(href)").get()
        if next_link:
            yield response.follow(next_link, self.parse)


class CAASpider(BaseRegulatorSpider):
    """Scrape UK CAA publications."""
    name = "caa_spider"
    allowed_domains = ["caa.co.uk"]
    start_urls = [
        "https://www.caa.co.uk/our-work/publications/",
    ]

    def parse(self, response):
        for item in response.css("div.publication-item"):
            title = item.css("h3 a::text").get("").strip()
            link = item.css("h3 a::attr(href)").get()
            date_str = item.css("span.date::text").get()

            if title and link:
                yield self._build_item(
                    title=title,
                    url=response.urljoin(link),
                    doc_type="publication",
                    published_date=date_str,
                )


class ICAOSpider(BaseRegulatorSpider):
    """Scrape ICAO publications and news."""
    name = "icao_spider"
    allowed_domains = ["icao.int"]
    start_urls = [
        "https://www.icao.int/Newsroom/Pages/default.aspx",
    ]

    def parse(self, response):
        for item in response.css("div.news-item"):
            title = item.css("h3 a::text, a.news-title::text").get("").strip()
            link = item.css("h3 a::attr(href), a.news-title::attr(href)").get()
            date_str = item.css("span.date::text").get()

            if title and link:
                yield self._build_item(
                    title=title,
                    url=response.urljoin(link),
                    doc_type="news_release",
                    published_date=date_str,
                )


class EurocontrolSpider(BaseRegulatorSpider):
    """Scrape Eurocontrol traffic reports and publications."""
    name = "eurocontrol_spider"
    allowed_domains = ["eurocontrol.int"]
    start_urls = [
        "https://www.eurocontrol.int/publications",
    ]

    def parse(self, response):
        for item in response.css("div.views-row"):
            title = item.css("h3 a::text, span.field-content a::text").get("").strip()
            link = item.css("h3 a::attr(href), span.field-content a::attr(href)").get()

            if title and link:
                yield self._build_item(
                    title=title,
                    url=response.urljoin(link),
                    doc_type="publication",
                )


class IATASpider(BaseRegulatorSpider):
    """Scrape IATA press releases and economics reports."""
    name = "iata_spider"
    allowed_domains = ["iata.org"]
    start_urls = [
        "https://www.iata.org/en/pressroom/",
    ]

    def parse(self, response):
        for item in response.css("div.listing-item"):
            title = item.css("h3::text, a.listing-item__title::text").get("").strip()
            link = item.css("a::attr(href)").get()
            date_str = item.css("span.listing-item__date::text").get()

            if title and link:
                yield self._build_item(
                    title=title,
                    url=response.urljoin(link),
                    doc_type="press_release",
                    published_date=date_str,
                )
