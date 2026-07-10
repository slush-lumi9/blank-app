"""Free, no-API-key news ingestion via RSS feeds."""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import datetime, timezone

import feedparser

from . import config

TICKER_RE = re.compile(r"\b[A-Z]{1,5}\b")

# Common English words that look like tickers but aren't, to cut down noise
# when we guess tickers from headline text alone.
_STOPWORDS = {
    "A", "I", "CEO", "CFO", "IPO", "US", "USA", "UK", "EU", "AI", "GDP",
    "Q1", "Q2", "Q3", "Q4", "ETF", "SEC", "FED", "FOMC", "NYSE", "NASDAQ",
}


@dataclass
class NewsItem:
    title: str
    summary: str
    link: str
    source: str
    published: str = ""
    likely_tickers: list[str] = field(default_factory=list)


def _guess_tickers(text: str) -> list[str]:
    candidates = {m for m in TICKER_RE.findall(text) if m not in _STOPWORDS}
    return sorted(candidates)[:5]


def fetch_news(feeds: list[str] | None = None, limit_per_feed: int = 15) -> list[NewsItem]:
    """Pull recent headlines from a list of RSS feeds.

    Network failures on individual feeds are swallowed so one dead feed
    doesn't take down the whole run; the caller just gets fewer items.
    """
    feeds = feeds or config.NEWS_FEEDS
    items: list[NewsItem] = []

    for url in feeds:
        try:
            parsed = feedparser.parse(url)
        except Exception:
            continue

        source = parsed.feed.get("title", url) if getattr(parsed, "feed", None) else url

        for entry in parsed.entries[:limit_per_feed]:
            title = entry.get("title", "").strip()
            if not title:
                continue
            summary = re.sub(r"<[^>]+>", "", entry.get("summary", "")).strip()
            published = entry.get("published", "") or entry.get("updated", "")
            items.append(
                NewsItem(
                    title=title,
                    summary=summary,
                    link=entry.get("link", ""),
                    source=source,
                    published=published,
                    likely_tickers=_guess_tickers(f"{title} {summary}"),
                )
            )

    return items


def dedupe(items: list[NewsItem]) -> list[NewsItem]:
    seen = set()
    unique = []
    for item in items:
        key = item.title.lower().strip()
        if key in seen:
            continue
        seen.add(key)
        unique.append(item)
    return unique


def fetch_top_news(limit: int = 25) -> list[NewsItem]:
    items = dedupe(fetch_news())
    return items[:limit]


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()
