# 🦞 OpenClaw — Automated Financial Markets Video Agent

OpenClaw is an agent that, once a day, pulls fresh stock-market news, uses an
LLM to reason about which stocks look like "next movers" and why, writes and
narrates a video script, renders it to MP4, and (optionally) uploads it to
YouTube.

**⚠️ Compliance note:** This produces automated commentary about individual
stocks. Every generated script includes a disclaimer that it is not
financial advice, but you are responsible for how you use and publish this
content. YouTube upload is disabled by default — see "Safety gate" below.

## Pipeline

1. **News** (`openclaw/news.py`) — pulls headlines from free RSS feeds (Yahoo
   Finance, CNBC, MarketWatch, Investing.com). No API key required.
2. **Market data** (`openclaw/market.py`) — snapshot quotes/volume via
   `yfinance` for a configurable watchlist plus any tickers spotted in the
   news. No API key required.
3. **Analysis** (`openclaw/analysis.py`) — sends headlines + quotes to Claude,
   which returns structured, hedged "next movers" reasoning as JSON.
   **Requires `ANTHROPIC_API_KEY`.**
4. **Script** (`openclaw/script.py`) — turns the analysis into narration
   segments plus a YouTube title/description/tags (disclaimer baked in).
5. **Narration** (`openclaw/tts.py`) — text-to-speech via `edge-tts` (free, no
   key required).
6. **Video** (`openclaw/slides.py`, `openclaw/video.py`) — renders a slide per
   segment (title cards + price charts for each mover) and stitches them
   with the narration audio into an MP4 via `moviepy`/`ffmpeg`.
7. **Upload** (`openclaw/youtube.py`) — publishes to YouTube via the YouTube
   Data API v3, gated behind an explicit safety switch (see below).

## Setup

```bash
pip install -r requirements.txt
```

You'll also need `ffmpeg` on your PATH (`apt install ffmpeg` / `brew install ffmpeg`).

Copy `.env.example` to `.env` and fill in `ANTHROPIC_API_KEY` at minimum:

```bash
cp .env.example .env
```

## Running it

**Dashboard** (recommended — lets you review before anything is published):

```bash
streamlit run streamlit_app.py
```

Click "Generate today's video", review the script/audio/video and the raw
mover analysis, then decide whether to upload.

**CLI** (e.g. for cron/CI):

```bash
python -m openclaw.cli            # generate only
python -m openclaw.cli --upload   # generate, then attempt upload
```

Output for each run is written to `output/<YYYY-MM-DD>/` (script, per-segment
audio, rendered slides, final `video.mp4`, and `metadata.json`).

## Safety gate: YouTube auto-upload is OFF by default

Publishing autonomously generated financial commentary with zero human
review is a real risk if the analysis is ever wrong, stale, or misleading.
Because of that, uploading requires **two** independent opt-ins:

1. Environment variable `OPENCLAW_AUTO_UPLOAD=true`
2. The caller passing `confirm=True` (the CLI's `--upload` flag / the
   dashboard's "Approve & upload" button do this for you)

Until both are true, `openclaw/youtube.py` raises `UploadNotConfirmed` instead
of publishing. Videos default to `private` visibility on YouTube
(`OPENCLAW_YT_PRIVACY`) even once uploads are enabled, so you can flip them to
public yourself after a final check.

### YouTube OAuth setup (only needed once you enable uploads)

1. In Google Cloud Console, create a project, enable the **YouTube Data API
   v3**, and create an OAuth client ID of type "Desktop app".
2. Download the JSON and save it as `client_secret.json` in the repo root
   (path configurable via `OPENCLAW_YT_CLIENT_SECRETS`).
3. The first upload attempt opens a browser for you to authorize; the
   resulting token is cached to `.youtube_token.json`
   (`OPENCLAW_YT_TOKEN_FILE`) and reused after that.

Both files are git-ignored — never commit them.

## Running it daily

`.github/workflows/daily-video.yml` runs the pipeline on weekday afternoons
via GitHub Actions and uploads the rendered video as a build artifact for
you to review. To enable actual YouTube publishing from CI, add these repo
secrets:

- `ANTHROPIC_API_KEY`
- `OPENCLAW_AUTO_UPLOAD` = `true`
- `YT_CLIENT_SECRET_JSON` = contents of your `client_secret.json`
- `YT_TOKEN_JSON` = contents of a `.youtube_token.json` you generated once
  locally (CI has no browser to complete the OAuth flow itself)

Without those upload-related secrets, the workflow still runs daily and
generates a video — it just won't publish it.

## Configuration

All tunables live in `openclaw/config.py` and are read from environment
variables — see `.env.example` for the full list (watchlist, channel/persona
name, TTS voice, video resolution, etc).
