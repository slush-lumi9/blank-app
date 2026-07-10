"""End-to-end orchestration: news -> analysis -> script -> TTS -> video -> (optional) upload."""
from __future__ import annotations

import dataclasses
import json
from datetime import date
from pathlib import Path

from . import config
from .analysis import analyze
from .market import get_watchlist_movers
from .news import fetch_top_news
from .script import build_script
from .tts import synthesize_script
from .video import render_video
from .youtube import UploadNotConfirmed, upload_video


@dataclasses.dataclass
class RunResult:
    run_dir: Path
    video_path: Path
    title: str
    description: str
    tags: list[str]
    market_summary: str
    uploaded_video_id: str | None = None


def _run_dir(run_date: date | None = None) -> Path:
    run_date = run_date or date.today()
    d = config.OUTPUT_DIR / run_date.isoformat()
    d.mkdir(parents=True, exist_ok=True)
    return d


def run_pipeline(upload: bool = False, run_date: date | None = None) -> RunResult:
    """Runs the full daily pipeline. `upload=True` still requires
    OPENCLAW_AUTO_UPLOAD=true in the environment (see youtube.py) — this is
    the human/automation approval switch, not a second copy of it.
    """
    run_dir = _run_dir(run_date)

    news_items = fetch_top_news()
    extra_tickers = sorted({t for n in news_items for t in n.likely_tickers})
    quotes = get_watchlist_movers(extra_tickers)

    analysis = analyze(news_items, quotes)
    script = build_script(analysis)

    (run_dir / "analysis.json").write_text(
        json.dumps(dataclasses.asdict(analysis), indent=2, default=str)
    )
    (run_dir / "script.json").write_text(
        json.dumps(dataclasses.asdict(script), indent=2, default=str)
    )

    narrated = synthesize_script(script, run_dir / "audio")
    video_path = render_video(narrated, run_dir)

    result = RunResult(
        run_dir=run_dir,
        video_path=video_path,
        title=script.title,
        description=script.description,
        tags=script.tags,
        market_summary=analysis.market_summary,
    )

    metadata = dataclasses.asdict(result)
    metadata["run_dir"] = str(run_dir)
    metadata["video_path"] = str(video_path)
    metadata["status"] = "generated"

    if upload:
        try:
            video_id = upload_video(
                video_path, script.title, script.description, script.tags, confirm=True
            )
            result.uploaded_video_id = video_id
            metadata["uploaded_video_id"] = video_id
            metadata["status"] = "uploaded"
        except UploadNotConfirmed as e:
            metadata["status"] = "upload_blocked"
            metadata["upload_error"] = str(e)

    (run_dir / "metadata.json").write_text(json.dumps(metadata, indent=2))
    return result
