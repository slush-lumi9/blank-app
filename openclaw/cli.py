"""CLI entry point: python -m openclaw.cli [--upload]"""
from __future__ import annotations

import argparse

from .pipeline import run_pipeline


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the OpenClaw daily market-movers video pipeline.")
    parser.add_argument(
        "--upload",
        action="store_true",
        help="Attempt to publish to YouTube (still requires OPENCLAW_AUTO_UPLOAD=true).",
    )
    args = parser.parse_args()

    result = run_pipeline(upload=args.upload)
    print(f"Run complete: {result.run_dir}")
    print(f"Video: {result.video_path}")
    print(f"Title: {result.title}")
    if result.uploaded_video_id:
        print(f"Uploaded: https://youtu.be/{result.uploaded_video_id}")
    else:
        print("Not uploaded (review the video, then run with --upload once OPENCLAW_AUTO_UPLOAD=true).")


if __name__ == "__main__":
    main()
