"""Turns a MarketAnalysis into a narrated video script + YouTube metadata."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date

from . import config
from .analysis import MarketAnalysis, Mover


@dataclass
class Segment:
    slide_title: str
    narration: str
    ticker: str | None = None  # if set, render a price chart for this segment


@dataclass
class VideoScript:
    title: str
    description: str
    tags: list[str]
    segments: list[Segment] = field(default_factory=list)

    @property
    def full_narration(self) -> str:
        return "\n\n".join(s.narration for s in self.segments)


_DIRECTION_PHRASE = {
    "up": "moving higher",
    "down": "under pressure",
    "mixed": "seeing mixed action",
}


def _mover_segment(m: Mover) -> Segment:
    move = ""
    if m.change_pct is not None:
        move = f" Shares are currently {m.change_pct:+.1f}% on the day."
    direction_phrase = _DIRECTION_PHRASE.get(m.direction, "in focus")
    narration = (
        f"Next up, {m.ticker}, {direction_phrase} today.{move} "
        f"{m.catalyst} {m.impact_note} "
        f"Confidence on this read: {m.confidence}."
    )
    return Segment(slide_title=f"{m.ticker} — {m.direction.upper()}", narration=narration, ticker=m.ticker)


def build_script(analysis: MarketAnalysis, top_n: int = 5) -> VideoScript:
    today = date.today().strftime("%B %d, %Y")

    intro = Segment(
        slide_title=f"{config.CHANNEL_NAME} — {today}",
        narration=(
            f"Welcome back to {config.CHANNEL_NAME}. I'm {config.PRESENTER_NAME}, "
            f"your automated markets analyst, and here's what's moving today, "
            f"{today}. {analysis.market_summary} "
            f"Quick reminder: {config.DISCLAIMER_SHORT}"
        ),
    )

    segments = [intro]
    for mover in analysis.movers[:top_n]:
        segments.append(_mover_segment(mover))

    outro = Segment(
        slide_title="That's a wrap",
        narration=(
            "That's today's rundown of the stocks and news catalysts we're watching. "
            f"{config.DISCLAIMER_LONG} "
            "Subscribe for tomorrow's movers, and see you next time."
        ),
    )
    segments.append(outro)

    top_tickers = [m.ticker for m in analysis.movers[:top_n]]
    title = f"{today}: {', '.join(top_tickers[:3])} — Today's Top Market Movers"
    if len(title) > 100:
        title = title[:97] + "..."

    description_lines = [
        f"Today's automated market movers rundown for {today}.",
        "",
        "Tickers covered: " + ", ".join(top_tickers),
        "",
        analysis.market_summary,
        "",
        config.DISCLAIMER_LONG,
        "",
        f"Generated automatically by {config.CHANNEL_NAME}'s OpenClaw agent.",
    ]

    tags = ["stock market", "stocks today", "market movers", "investing", "finance"]
    tags += [t.lower() for t in top_tickers]

    return VideoScript(
        title=title,
        description="\n".join(description_lines),
        tags=tags,
        segments=segments,
    )
