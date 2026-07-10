"""Text-to-speech narration via edge-tts (free, no API key required)."""
from __future__ import annotations

import asyncio
from dataclasses import dataclass
from pathlib import Path

import edge_tts

from . import config
from .script import VideoScript


@dataclass
class NarratedSegment:
    slide_title: str
    narration: str
    ticker: str | None
    audio_path: Path


async def _synthesize_one(text: str, out_path: Path, voice: str) -> None:
    communicate = edge_tts.Communicate(text, voice)
    await communicate.save(str(out_path))


async def _synthesize_all(script: VideoScript, out_dir: Path, voice: str) -> list[NarratedSegment]:
    out_dir.mkdir(parents=True, exist_ok=True)
    narrated = []
    for i, segment in enumerate(script.segments):
        audio_path = out_dir / f"segment_{i:02d}.mp3"
        await _synthesize_one(segment.narration, audio_path, voice)
        narrated.append(
            NarratedSegment(
                slide_title=segment.slide_title,
                narration=segment.narration,
                ticker=segment.ticker,
                audio_path=audio_path,
            )
        )
    return narrated


def synthesize_script(script: VideoScript, out_dir: Path, voice: str | None = None) -> list[NarratedSegment]:
    """Synchronous wrapper: renders one MP3 per script segment."""
    voice = voice or config.TTS_VOICE
    return asyncio.run(_synthesize_all(script, out_dir, voice))
