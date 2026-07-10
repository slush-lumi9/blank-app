"""Market data via yfinance (no API key required)."""
from __future__ import annotations

from dataclasses import dataclass

import yfinance as yf

from . import config


@dataclass
class Quote:
    ticker: str
    price: float | None
    change: float | None
    change_pct: float | None
    volume: int | None
    avg_volume: int | None
    day_high: float | None
    day_low: float | None

    @property
    def volume_ratio(self) -> float | None:
        if not self.volume or not self.avg_volume:
            return None
        return self.volume / self.avg_volume


def get_quotes(tickers: list[str]) -> list[Quote]:
    """Fetch a lightweight snapshot quote for each ticker.

    Unknown/delisted tickers (common when guessed from headline text) are
    skipped rather than raising, since callers pass in noisy candidates.
    """
    quotes: list[Quote] = []
    if not tickers:
        return quotes

    data = yf.Tickers(" ".join(tickers))
    for ticker in tickers:
        try:
            t = data.tickers.get(ticker)
            if t is None:
                continue
            info = t.fast_info
            price = getattr(info, "last_price", None)
            prev_close = getattr(info, "previous_close", None)
            change = price - prev_close if price is not None and prev_close else None
            change_pct = (change / prev_close * 100) if change is not None and prev_close else None
            quotes.append(
                Quote(
                    ticker=ticker,
                    price=price,
                    change=change,
                    change_pct=change_pct,
                    volume=getattr(info, "last_volume", None),
                    avg_volume=getattr(info, "three_month_average_volume", None),
                    day_high=getattr(info, "day_high", None),
                    day_low=getattr(info, "day_low", None),
                )
            )
        except Exception:
            continue

    return quotes


def get_watchlist_movers(extra_tickers: list[str] | None = None) -> list[Quote]:
    """Combine the default watchlist with any extra tickers found in the
    news scan, then rank by absolute % move for the video's "movers" segment.
    """
    tickers = list(dict.fromkeys(config.DEFAULT_WATCHLIST + (extra_tickers or [])))
    quotes = get_quotes(tickers)
    quotes.sort(key=lambda q: abs(q.change_pct or 0), reverse=True)
    return quotes


def get_history(ticker: str, period: str = "5d", interval: str = "15m"):
    """Return a price history DataFrame for chart rendering."""
    return yf.Ticker(ticker).history(period=period, interval=interval)
