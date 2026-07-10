"""Renders static slide images (PIL text cards + matplotlib price charts)."""
from __future__ import annotations

import textwrap
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from PIL import Image, ImageDraw, ImageFont

from . import config, market

BG_COLOR = (12, 16, 24)
ACCENT = (64, 200, 150)
TEXT_COLOR = (235, 238, 242)
MUTED = (150, 160, 175)


def _load_font(size: int) -> ImageFont.FreeTypeFont:
    candidates = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    ]
    for path in candidates:
        if Path(path).exists():
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def render_text_slide(title: str, body: str, out_path: Path) -> Path:
    w, h = config.VIDEO_WIDTH, config.VIDEO_HEIGHT
    img = Image.new("RGB", (w, h), BG_COLOR)
    draw = ImageDraw.Draw(img)

    title_font = _load_font(72)
    body_font = _load_font(40)

    draw.rectangle([(0, 0), (w, 12)], fill=ACCENT)
    draw.text((80, 100), title, font=title_font, fill=TEXT_COLOR)
    draw.text((80, 200), config.CHANNEL_NAME.upper(), font=_load_font(28), fill=MUTED)

    wrapped = textwrap.fill(body, width=60)
    draw.multiline_text((80, 340), wrapped, font=body_font, fill=TEXT_COLOR, spacing=18)

    img.save(out_path)
    return out_path


def render_ticker_slide(ticker: str, title: str, body: str, out_path: Path) -> Path:
    """Text card with a small embedded price chart for a given ticker."""
    w, h = config.VIDEO_WIDTH, config.VIDEO_HEIGHT
    img = Image.new("RGB", (w, h), BG_COLOR)
    draw = ImageDraw.Draw(img)

    draw.rectangle([(0, 0), (w, 12)], fill=ACCENT)
    draw.text((80, 90), title, font=_load_font(64), fill=TEXT_COLOR)

    wrapped = textwrap.fill(body, width=48)
    draw.multiline_text((80, 220), wrapped, font=_load_font(36), fill=TEXT_COLOR, spacing=16)

    chart_path = out_path.with_suffix(".chart.png")
    try:
        hist = market.get_history(ticker)
        if hist is not None and not hist.empty:
            fig, ax = plt.subplots(figsize=(9, 4), dpi=100)
            fig.patch.set_facecolor("#0c1018")
            ax.set_facecolor("#0c1018")
            color = ACCENT if hist["Close"].iloc[-1] >= hist["Close"].iloc[0] else (220, 90, 90)
            ax.plot(hist.index, hist["Close"], color=[c / 255 for c in color], linewidth=2.5)
            ax.set_title(f"{ticker} — 5 day", color="#ebeef2", fontsize=16)
            ax.tick_params(colors="#96a0af", labelsize=9)
            for spine in ax.spines.values():
                spine.set_color("#2a3038")
            fig.tight_layout()
            fig.savefig(chart_path, facecolor=fig.get_facecolor())
            plt.close(fig)

            chart_img = Image.open(chart_path).convert("RGB")
            chart_img = chart_img.resize((1400, 620))
            img.paste(chart_img, (260, 380))
    except Exception:
        pass
    finally:
        if chart_path.exists():
            chart_path.unlink()

    img.save(out_path)
    return out_path
