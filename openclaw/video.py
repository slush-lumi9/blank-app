"""Stitches per-segment slide images + TTS audio into a single MP4."""
from __future__ import annotations

from pathlib import Path

from moviepy.editor import AudioFileClip, ImageClip, concatenate_videoclips

from . import config, slides
from .tts import NarratedSegment


def render_video(narrated_segments: list[NarratedSegment], out_dir: Path, filename: str = "video.mp4") -> Path:
    out_dir.mkdir(parents=True, exist_ok=True)
    clips = []

    for i, seg in enumerate(narrated_segments):
        slide_path = out_dir / f"slide_{i:02d}.png"
        if seg.ticker:
            slides.render_ticker_slide(seg.ticker, seg.slide_title, seg.narration, slide_path)
        else:
            slides.render_text_slide(seg.slide_title, seg.narration, slide_path)

        audio_clip = AudioFileClip(str(seg.audio_path))
        image_clip = (
            ImageClip(str(slide_path))
            .set_duration(audio_clip.duration + 0.4)
            .set_audio(audio_clip)
        )
        clips.append(image_clip)

    final = concatenate_videoclips(clips, method="compose")
    out_path = out_dir / filename
    final.write_videofile(
        str(out_path),
        fps=config.VIDEO_FPS,
        codec="libx264",
        audio_codec="aac",
        threads=4,
        logger=None,
    )

    for clip in clips:
        clip.close()
    final.close()

    return out_path
