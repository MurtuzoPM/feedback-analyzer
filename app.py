"""Feedback Analyzer – Streamlit dashboard.

    streamlit run app.py

This file only wires the pieces together: the sidebar (fa/ui/sidebar.py) gives the data and settings, the AI
pipeline (fa/pipeline.py) analyses the comments, and each tab is drawn by its own module in fa/ui/tabs/.
"""
from __future__ import annotations

import pandas as pd
import streamlit as st

from fa.models import SENTIMENT_BACKENDS
from fa.pipeline import analyse, prepare
from fa.ui import sidebar, style
from fa.ui.tabs import comments, course_report, evaluation, overview, responsible_ai, try_comment

style.setup_page()


@st.cache_data(show_spinner="Running the AI pipeline…")
def run_pipeline(raw: pd.DataFrame, text_col, course_col, semester_col, rating_col, names, s_backend, t_backend):
    df = prepare(raw, text_col, course_col, semester_col, rating_col, list(names))
    return analyse(df, s_backend, t_backend)


cfg = sidebar.settings()
if cfg is None:
    style.header("Student Feedback Analyzer", "Upload a survey export to begin", ["Upload CSV / Excel"])
    st.info("Upload a survey export with one comment per row (sidebar), or switch to the sample survey.",
            icon=":material/upload_file:")
    st.stop()

try:
    data = run_pipeline(cfg.raw, cfg.text_col, cfg.course_col, cfg.semester_col, cfg.rating_col, cfg.extra_names,
                        cfg.sentiment_backend, cfg.topic_backend)
except FileNotFoundError as e:
    st.error(f"{e}. Run `python train.py` first.", icon=":material/error:")
    st.stop()

df, semesters = sidebar.filters(data)

style.header(
    "Student Feedback Analyzer",
    "AI analysis of course feedback in English, Russian and Tajik",
    [cfg.source_label, f"{len(df):,} comments", "Model: " + SENTIMENT_BACKENDS[cfg.sentiment_backend].split(" (")[0]],
)
if df.empty:
    st.warning("No comments match the filters.", icon=":material/filter_alt_off:")
    st.stop()

tabs = st.tabs([":material/insights: Overview", ":material/description: Course report", ":material/forum: Comments",
                ":material/science: Try a comment", ":material/analytics: Model evaluation",
                ":material/verified_user: Responsible AI"])
with tabs[0]:
    overview.render(df, semesters)
with tabs[1]:
    course_report.render(df, cfg)
with tabs[2]:
    comments.render(df)
with tabs[3]:
    try_comment.render(cfg)
with tabs[4]:
    evaluation.render()
with tabs[5]:
    responsible_ai.render()

style.footer()
