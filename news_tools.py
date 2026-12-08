from contextlib import closing
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime

import feedparser
import psycopg2

from database import SCHEMA_NAME, get_database_url, is_news_processed, save_news_entry


def fetch_ai_news():
    with closing(psycopg2.connect(get_database_url())) as conn:
        with conn:
            with conn.cursor() as c:
                c.execute(
                    f"SELECT published FROM {SCHEMA_NAME}.processed_news "
                    "ORDER BY published DESC LIMIT 1"
                )
                row = c.fetchone()
                last_published_time = datetime.fromisoformat(row[0]) if row else None

    feeds = [
        "https://www.technologyreview.com/topic/computing/feed/",
        "https://techcrunch.com/feed/",
        "https://venturebeat.com/feed/",
        "https://www.hpcwire.com/aiwire/aiwire/feed/",
        "https://www.theverge.com/rss/index.xml",
    ]

    new_items = []

    for url in feeds:
        feed = feedparser.parse(url)
        for entry in feed.entries:
            summary = getattr(entry, "summary", None) or getattr(entry, "description", "")
            if not entry.title or not entry.link:
                continue
            if is_news_processed(entry.link):
                continue

            try:
                published = parsedate_to_datetime(
                    getattr(entry, "published", None) or getattr(entry, "updated", None)
                )
            except (AttributeError, ValueError, TypeError):
                published = datetime.now(timezone.utc)

            if (
                last_published_time
                and published.astimezone(timezone.utc)
                <= last_published_time.astimezone(timezone.utc)
            ):
                continue

            news = {
                "title": entry.title,
                "summary": summary,
                "link": entry.link,
                "published": published.isoformat(),
            }

            save_news_entry(news["title"], news["summary"], news["link"], news["published"])
            new_items.append(news)

    return new_items