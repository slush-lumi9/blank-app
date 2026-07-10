import json
from pathlib import Path

import streamlit as st

from openclaw import config
from openclaw.pipeline import run_pipeline
from openclaw.youtube import UploadNotConfirmed, upload_video

st.set_page_config(page_title=config.CHANNEL_NAME, page_icon="🦞", layout="wide")

st.title(f"🦞 {config.CHANNEL_NAME} — OpenClaw Agent")
st.caption(
    "Generates a daily 'market movers' video from news + price data, "
    "for you to review before it goes anywhere near YouTube."
)

if not config.ANTHROPIC_API_KEY:
    st.warning("ANTHROPIC_API_KEY is not set — analysis will fail until you set it.")

auto_upload_on = config.YOUTUBE_AUTO_UPLOAD
st.sidebar.header("Status")
st.sidebar.write(f"Auto-upload enabled: **{auto_upload_on}**")
st.sidebar.write(f"YouTube privacy on publish: **{config.YOUTUBE_PRIVACY_STATUS}**")
if not auto_upload_on:
    st.sidebar.info(
        "Set OPENCLAW_AUTO_UPLOAD=true in your environment to unlock the "
        "'Approve & Upload' button. This is intentionally off by default."
    )

runs_dir = config.OUTPUT_DIR
existing_runs = sorted([p for p in runs_dir.glob("*") if p.is_dir()], reverse=True) if runs_dir.exists() else []

col1, col2 = st.columns([1, 2])
with col1:
    if st.button("▶️ Generate today's video", type="primary"):
        with st.spinner("Fetching news, analyzing movers, writing script, rendering video..."):
            try:
                result = run_pipeline(upload=False)
                st.session_state["last_run_dir"] = str(result.run_dir)
                st.success(f"Done: {result.run_dir}")
            except Exception as e:
                st.error(f"Pipeline failed: {e}")

with col2:
    run_options = [str(p) for p in existing_runs] or ["(no runs yet)"]
    default_index = (
        run_options.index(st.session_state["last_run_dir"])
        if st.session_state.get("last_run_dir") in run_options
        else 0
    )
    selected = st.selectbox("View a run", options=run_options, index=default_index)

if existing_runs and selected != "(no runs yet)":
    run_dir = Path(selected)
    metadata_path = run_dir / "metadata.json"
    video_path = run_dir / "video.mp4"

    if metadata_path.exists():
        metadata = json.loads(metadata_path.read_text())

        st.subheader(metadata.get("title", "Untitled run"))
        st.write(metadata.get("market_summary", ""))

        if video_path.exists():
            st.video(str(video_path))

        with st.expander("YouTube description"):
            st.text(metadata.get("description", ""))
        with st.expander("Tags"):
            st.write(", ".join(metadata.get("tags", [])))

        analysis_path = run_dir / "analysis.json"
        if analysis_path.exists():
            with st.expander("Raw mover analysis (JSON)"):
                st.json(json.loads(analysis_path.read_text()))

        st.divider()
        status = metadata.get("status", "generated")
        st.write(f"Status: **{status}**")

        if status == "uploaded":
            video_id = metadata.get("uploaded_video_id")
            st.success(f"Already uploaded: https://youtu.be/{video_id}")
        else:
            approve = st.button("✅ Approve & upload to YouTube", disabled=not auto_upload_on)
            if not auto_upload_on:
                st.caption("Disabled until OPENCLAW_AUTO_UPLOAD=true is set in the environment.")
            if approve:
                with st.spinner("Uploading to YouTube..."):
                    try:
                        video_id = upload_video(
                            video_path,
                            metadata["title"],
                            metadata["description"],
                            metadata["tags"],
                            confirm=True,
                        )
                        metadata["status"] = "uploaded"
                        metadata["uploaded_video_id"] = video_id
                        metadata_path.write_text(json.dumps(metadata, indent=2))
                        st.success(f"Uploaded: https://youtu.be/{video_id}")
                    except UploadNotConfirmed as e:
                        st.error(str(e))
                    except Exception as e:
                        st.error(f"Upload failed: {e}")
    else:
        st.info("This run has no metadata.json yet (still generating?).")
else:
    st.info("No runs yet — click 'Generate today's video' to start.")
