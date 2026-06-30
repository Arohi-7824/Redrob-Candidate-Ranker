"""
streamlit_app.py — Redrob Candidate Ranker, interactive UI.

Run locally with:
    streamlit run streamlit_app.py

Upload a candidates.jsonl file, watch the ranker score it, and download
the resulting top-N submission CSV. Built on top of the same src/ modules
used by main.py — no duplicated scoring logic.
"""

import io
import json
import time

import streamlit as st
import pandas as pd

from src.ranker import rank_candidates
from src.writer import HEADER
from src.reasoning import build_reasoning


st.set_page_config(
    page_title="Redrob Candidate Ranker",
    page_icon="🎯",
    layout="wide",
    initial_sidebar_state="expanded",
)


st.markdown("""
<style>
    .stApp {
        background: linear-gradient(180deg, #0F172A 0%, #1E293B 100%);
    }
    [data-testid="stSidebar"] {
        background: #0F172A;
        border-right: 1px solid #1E293B;
    }
    h1, h2, h3 {
        color: #FFFFFF !important;
        font-family: 'Calibri', sans-serif;
    }
    p, li, label, .stMarkdown {
        color: #CBD5E1 !important;
    }
    .metric-card {
        background: #1E293B;
        border-radius: 12px;
        padding: 20px;
        text-align: center;
        border: 1px solid #334155;
    }
    .metric-value {
        font-size: 32px;
        font-weight: 700;
        color: #14B8A6;
    }
    .metric-label {
        font-size: 13px;
        color: #94A3B8;
        margin-top: 4px;
    }
    .stButton button {
        background: #0D9488;
        color: white;
        border: none;
        border-radius: 8px;
        font-weight: 600;
        padding: 10px 24px;
    }
    .stButton button:hover {
        background: #14B8A6;
        color: white;
    }
    .stDownloadButton button {
        background: #10B981;
        color: white;
        border: none;
        border-radius: 8px;
        font-weight: 600;
    }
    .stDownloadButton button:hover {
        background: #34D399;
    }
    [data-testid="stFileUploader"] {
        background: #1E293B;
        border-radius: 12px;
        padding: 10px;
        border: 1px dashed #334155;
    }
    .candidate-card {
        background: #1E293B;
        border-radius: 10px;
        padding: 16px 20px;
        margin-bottom: 10px;
        border: 1px solid #334155;
    }
    .rank-badge {
        display: inline-block;
        background: #0D9488;
        color: white;
        font-weight: 700;
        font-size: 13px;
        padding: 2px 10px;
        border-radius: 20px;
        margin-right: 10px;
    }
    .score-badge {
        float: right;
        color: #14B8A6;
        font-weight: 700;
        font-size: 15px;
    }
    .candidate-title {
        color: #FFFFFF;
        font-weight: 600;
        font-size: 16px;
    }
    .candidate-sub {
        color: #94A3B8;
        font-size: 13px;
        margin-top: 2px;
    }
    .candidate-reasoning {
        color: #CBD5E1;
        font-size: 13px;
        margin-top: 8px;
        line-height: 1.5;
    }
</style>
""", unsafe_allow_html=True)

st.markdown("# Redrob Candidate Ranker")
st.markdown(
    "<p style='color:#94A3B8; font-size:16px; margin-top:-10px;'>"
    "Upload a candidates JSONL file and get a ranked, explainable shortlist "
    "in seconds.</p>",
    unsafe_allow_html=True,
)

st.markdown("---")

uploaded = st.file_uploader(
    "Upload candidates.jsonl",
    type=["jsonl"],
    help="One JSON candidate object per line, matching the Redrob candidate schema.",
)

if uploaded is None:
    with st.sidebar:
        st.markdown("## 🎯 Redrob Ranker")
        st.markdown(
            "<p style='color:#94A3B8; font-size:13px;'>"
            "Multi-signal candidate ranking — no keywords, no LLM calls, "
            "CPU-only.</p>",
            unsafe_allow_html=True,
        )
        st.markdown("---")
        st.markdown(
            "<p style='color:#64748B; font-size:12px;'>"
            "Upload a file to see ranking options here.</p>",
            unsafe_allow_html=True,
        )
    st.info(" Upload a `.jsonl` file to get started. Try `sample_candidates.jsonl` for a quick test.")
    st.stop()


raw_bytes = uploaded.read()
lines = raw_bytes.decode("utf-8").splitlines()

candidates = []
parse_errors = 0
for line in lines:
    line = line.strip()
    if not line:
        continue
    try:
        candidates.append(json.loads(line))
    except json.JSONDecodeError:
        parse_errors += 1

if not candidates:
    st.error("No valid candidate records found in this file. Check the JSONL format.")
    st.stop()

if parse_errors:
    st.warning(f"Skipped {parse_errors} malformed line(s).")


with st.sidebar:
    st.markdown("## Redrob Ranker")
    st.markdown(
        "<p style='color:#94A3B8; font-size:13px;'>"
        "Multi-signal candidate ranking — no keywords, no LLM calls, "
        "CPU-only.</p>",
        unsafe_allow_html=True,
    )

    # st.markdown("---")
    # st.caption(f"{len(candidates):,} candidates loaded from this file.")

    st.markdown("---")
    st.markdown("### 📊 Scoring Weights")
    st.markdown(
        """
        <div style="font-size:13px; line-height:2;">
        <span style="color:#EF4444;">●</span> Title Alignment — <b style="color:#fff;">25%</b><br>
        <span style="color:#14B8A6;">●</span> Skills Match — <b style="color:#fff;">25%</b><br>
        <span style="color:#7C3AED;">●</span> Career Narrative — <b style="color:#fff;">20%</b><br>
        <span style="color:#10B981;">●</span> Behavioral — <b style="color:#fff;">15%</b><br>
        <span style="color:#0369A1;">●</span> Experience Fit — <b style="color:#fff;">10%</b><br>
        <span style="color:#F59E0B;">●</span> Education — <b style="color:#fff;">5%</b>
        </div>
        """,
        unsafe_allow_html=True,
    )

top_n = len(candidates)


run = st.button(f" Rank {len(candidates):,} Candidates", type="primary")

if "ranked" not in st.session_state:
    st.session_state.ranked = None

if run:
    progress_placeholder = st.empty()
    with progress_placeholder.container():
        with st.spinner(f"Scoring {len(candidates):,} candidates across 6 signals..."):
            t0 = time.time()
            ranked = rank_candidates(candidates, top_n=top_n, verbose=False)
            elapsed = time.time() - t0
    progress_placeholder.empty()
    st.session_state.ranked = ranked
    st.session_state.elapsed = elapsed
    st.session_state.total_input = len(candidates)


if st.session_state.ranked:
    ranked = st.session_state.ranked
    elapsed = st.session_state.elapsed
    total_input = st.session_state.total_input

    honeypots = sum(1 for _, _, comp in ranked if comp.get("honeypot"))
    avg_score = sum(s for s, _, _ in ranked) / len(ranked)
    top_score = ranked[0][0] if ranked else 0.0

    st.markdown("### Run Summary")
    c1, c2, c3, c4 = st.columns(4)
    for col, value, label in [
        (c1, f"{total_input:,}", "Candidates Scored"),
        (c2, f"{elapsed:.2f}s", "Runtime"),
        (c3, f"{top_score:.4f}", "Top Score"),
        (c4, f"{honeypots}", "Honeypots Flagged"),
    ]:
        with col:
            st.markdown(
                f"""
                <div class="metric-card">
                    <div class="metric-value">{value}</div>
                    <div class="metric-label">{label}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

    st.markdown("<br>", unsafe_allow_html=True)

    # ── Build the dataframe / CSV ───────────────────────────────────────────
    rows = []
    for score, candidate, components in ranked:
        cid = candidate.get("candidate_id", "")
        reasoning = build_reasoning(candidate, score, components)
        rows.append((f"{score:.4f}", cid, reasoning, candidate))

    rows.sort(key=lambda r: (-float(r[0]), r[1]))

    csv_rows = []
    for rank, (score_str, cid, reasoning, _candidate) in enumerate(rows, 1):
        csv_rows.append({"candidate_id": cid, "rank": rank, "score": score_str, "reasoning": reasoning})

    df = pd.DataFrame(csv_rows, columns=HEADER)

    csv_buffer = io.StringIO()
    df.to_csv(csv_buffer, index=False)
    csv_bytes = csv_buffer.getvalue().encode("utf-8")

    # ── Download + tabs ──────────────────────────────────────────────────────
    dl_col, _ = st.columns([1, 3])
    with dl_col:
        st.download_button(
            "⬇️ Download submission.csv",
            data=csv_bytes,
            file_name="submission.csv",
            mime="text/csv",
            width="stretch",
        )

    tab1, tab2 = st.tabs(["🏆 Ranked Candidates", "📋 Raw Table"])

    with tab1:
        st.markdown(f"#### Top {min(20, len(rows))} of {len(rows)}")

        for rank, (score_str, cid, reasoning, candidate) in enumerate(rows[:20], 1):
            p = candidate.get("profile", {})
            title = p.get("current_title", "N/A")
            company = p.get("current_company", "N/A")
            yoe = p.get("years_of_experience", 0)
            location = p.get("location", "N/A")

            st.markdown(
                f"""
                <div class="candidate-card">
                    <span class="rank-badge">#{rank}</span>
                    <span class="score-badge">{score_str}</span>
                    <div class="candidate-title">{title} · {cid}</div>
                    <div class="candidate-sub">{company} · {yoe:.1f}yr · {location}</div>
                    <div class="candidate-reasoning">{reasoning}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

        if len(rows) > 20:
            st.caption(f"Showing top 20 of {len(rows)}. Download the CSV for the full list.")

    with tab2:
        st.dataframe(df, width="stretch", height=600)

else:
    st.markdown(
        "<p style='color:#64748B; text-align:center; padding: 40px 0;'>"
        "Click <b>Rank Candidates</b> above to run the scoring pipeline.</p>",
        unsafe_allow_html=True,
    )
