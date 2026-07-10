"""LLM-driven news-impact analysis and "next movers" ranking.

Takes raw headlines + price snapshots and asks Claude to reason about
which tickers are likely to be in play and why, returning structured JSON.
The model is explicitly instructed to hedge appropriately and never present
predictions as certainties.
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import datetime

import anthropic

from . import config
from .market import Quote
from .news import NewsItem

SYSTEM_PROMPT = """\
You are a markets research analyst assistant. You are given recent financial \
news headlines and current price/volume snapshots for a watchlist of tickers. \

Your job: identify which stocks are most likely to see continued price \
action ("next movers") based on the news catalysts, and explain the \
mechanism of impact in plain language.

Rules:
- Be analytical and hedged, never certain. Use language like "could", \
"may", "suggests" rather than "will".
- Do not fabricate news or price data. Only reason from what's given.
- Do not give direct buy/sell/hold instructions or price targets.
- Flag speculative or unconfirmed reports as such.
- Output ONLY valid JSON matching the schema below, no prose outside it.

Schema:
{
  "market_summary": "2-3 sentence overview of today's overall tone",
  "movers": [
    {
      "ticker": "AAPL",
      "headline": "short reference to the driving news item",
      "direction": "up | down | mixed",
      "catalyst": "1-2 sentence plain-English explanation of the news and why it matters",
      "impact_note": "1 sentence hedged comment on potential continued impact",
      "confidence": "low | medium | high"
    }
  ]
}
"""


@dataclass
class Mover:
    ticker: str
    headline: str
    direction: str
    catalyst: str
    impact_note: str
    confidence: str
    price: float | None = None
    change_pct: float | None = None


@dataclass
class MarketAnalysis:
    market_summary: str
    movers: list[Mover] = field(default_factory=list)
    generated_at: str = ""


def _build_user_prompt(news_items: list[NewsItem], quotes: list[Quote]) -> str:
    headlines = "\n".join(
        f"- [{n.source}] {n.title}"
        + (f" -- {n.summary[:200]}" if n.summary else "")
        for n in news_items
    )
    quote_lines = "\n".join(
        f"- {q.ticker}: price=${q.price:.2f} change={q.change_pct:+.2f}% "
        f"volume_ratio_vs_3mo_avg={q.volume_ratio:.2f}x"
        if q.price and q.change_pct is not None
        else f"- {q.ticker}: data unavailable"
        for q in quotes
    )
    return (
        f"RECENT HEADLINES:\n{headlines}\n\n"
        f"WATCHLIST SNAPSHOT:\n{quote_lines}\n\n"
        "Analyze and return the JSON described in your instructions."
    )


def analyze(news_items: list[NewsItem], quotes: list[Quote]) -> MarketAnalysis:
    if not config.ANTHROPIC_API_KEY:
        raise RuntimeError(
            "ANTHROPIC_API_KEY is not set. Export it before running analysis."
        )

    client = anthropic.Anthropic(api_key=config.ANTHROPIC_API_KEY)
    prompt = _build_user_prompt(news_items, quotes)

    response = client.messages.create(
        model=config.ANALYSIS_MODEL,
        max_tokens=2000,
        system=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": prompt}],
    )

    raw_text = "".join(block.text for block in response.content if block.type == "text")
    raw_text = raw_text.strip()
    if raw_text.startswith("```"):
        raw_text = raw_text.strip("`")
        raw_text = raw_text.split("\n", 1)[1] if "\n" in raw_text else raw_text

    data = json.loads(raw_text)

    price_by_ticker = {q.ticker: q for q in quotes}
    movers = []
    for m in data.get("movers", []):
        q = price_by_ticker.get(m.get("ticker", ""))
        movers.append(
            Mover(
                ticker=m.get("ticker", "?"),
                headline=m.get("headline", ""),
                direction=m.get("direction", "mixed"),
                catalyst=m.get("catalyst", ""),
                impact_note=m.get("impact_note", ""),
                confidence=m.get("confidence", "low"),
                price=q.price if q else None,
                change_pct=q.change_pct if q else None,
            )
        )

    return MarketAnalysis(
        market_summary=data.get("market_summary", ""),
        movers=movers,
        generated_at=datetime.now().isoformat(),
    )
