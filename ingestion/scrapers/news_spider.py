"""
Aviation news scraper — scrapes trusted aviation news sources.
"""
import scrapy
from datetime import datetime
import hashlib


class AviationNewsSpider(scrapy.Spider):
    """Scrape multiple aviation news sources."""
    name = "aviation_news"
    
    custom_settings = {
        "ROBOTSTXT_OBEY": True,
        "CONCURRENT_REQUESTS": 2,
        "DOWNLOAD_DELAY": 3,
        "USER_AGENT": "AviationIntelBot/1.0 (Research)",
        "FEEDS": {
            "output/news_%(time)s.jsonl": {"format": "jsonlines"},
        },
    }

    # Trusted aviation news RSS/HTML sources
    start_urls = [
        "https://www.flightglobal.com/news",
        "https://simpleflying.com/news/",
        "https://www.aviationweek.com/air-transport",
    ]

    def parse(self, response):
        # Generic article extraction
        for article in response.css("article, div.article-item, div.post-item"):
            title = article.css("h2 a::text, h3 a::text, a.title::text").get("").strip()
            link = article.css("h2 a::attr(href), h3 a::attr(href), a.title::attr(href)").get()
            date_str = article.css("time::attr(datetime), span.date::text, span.published::text").get()
            summary = article.css("p.summary::text, div.excerpt::text, p.desc::text").get("").strip()

            if title and link:
                full_url = response.urljoin(link)
                yield {
                    "title": title,
                    "source": response.url.split("/")[2],
                    "source_url": full_url,
                    "published_at": date_str,
                    "summary": summary,
                    "scraped_at": datetime.utcnow().isoformat(),
                    "content_hash": hashlib.sha256(full_url.encode()).hexdigest(),
                    "data_tier": "bronze",
                }

        # Follow pagination
        next_page = response.css("a.next::attr(href), a[rel='next']::attr(href)").get()
        if next_page:
            yield response.follow(next_page, self.parse)
