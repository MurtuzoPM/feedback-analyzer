"""Sidebar: choose the data, map its columns, pick the models, then filter the analysed comments."""
from __future__ import annotations

import io
from dataclasses import dataclass

import pandas as pd
import streamlit as st

from fa.config import LANGUAGES, SAMPLE_SURVEY_CSV
from fa.models import SENTIMENT_BACKENDS, TOPIC_BACKENDS, transformers_available
from fa.public_data import PUBLIC_CSV
from fa.summarize import PROVIDERS
from fa.ui.style import side_label

SOURCES = {
    "sample": "Sample survey (demo)",
    "public": "Real public dataset (English)",
    "upload": "Upload CSV / Excel",
}
NONE = "(none)"


@dataclass
class Settings:
    source: str
    raw: pd.DataFrame
    text_col: str
    course_col: str | None
    semester_col: str | None
    rating_col: str | None
    sentiment_backend: str
    topic_backend: str
    provider: str
    api_key: str | None
    llm_model: str | None
    extra_names: tuple[str, ...]

    @property
    def source_label(self) -> str:
        return SOURCES[self.source]


@st.cache_data(show_spinner=False)
def read_upload(data: bytes, name: str) -> pd.DataFrame:
    buf = io.BytesIO(data)
    return pd.read_excel(buf) if name.lower().endswith(("xlsx", "xls")) else pd.read_csv(buf)


@st.cache_data(show_spinner=False)
def read_csv(path: str) -> pd.DataFrame:
    return pd.read_csv(path)


def guess(cols: list[str], *keys: str) -> str | None:
    """First column whose name contains one of the keys (case-insensitive)."""
    return next((c for c in cols if any(k in c.lower() for k in keys)), None)


def semester_key(s: str):
    """Chronological order for labels like 'Spring 2026' / 'Fall 2026'."""
    parts = str(s).split()
    season = {"spring": 0, "summer": 1, "fall": 2, "autumn": 2, "winter": 3}
    year = next((int(p) for p in parts if p.isdigit()), 0)
    return year, season.get(parts[0].lower(), 9) if parts else 9, str(s)


def _load_data(source: str) -> pd.DataFrame | None:
    if source == "upload":
        up = st.sidebar.file_uploader("Survey export", type=["csv", "xlsx", "xls"],
                                      help="One comment per row. Course, semester and rating columns are optional.")
        return None if up is None else read_upload(up.getvalue(), up.name)
    if source == "public":
        return read_csv(str(PUBLIC_CSV)).rename(columns={"category": "survey question", "sentiment": "human label"})
    return read_csv(str(SAMPLE_SURVEY_CSV))


def settings() -> Settings | None:
    """Draws the data and model controls. Returns None until the user has provided data."""
    sb = st.sidebar
    sb.title("Feedback Analyzer")
    sb.caption("Student course feedback in English, Russian and Tajik")

    side_label("Data")
    source = sb.radio("Data source", list(SOURCES), format_func=SOURCES.get, label_visibility="collapsed",
                      help="The public dataset contains real feedback from 185 students at a university in North India (Kaggle).")
    raw = _load_data(source)
    if raw is None:
        return None

    cols = list(raw.columns)
    with sb.expander("Column mapping", icon=":material/table_chart:", expanded=source == "upload"):
        text_col = st.selectbox("Comment text", cols,
                                index=cols.index(guess(cols, "comment", "text", "feedback") or cols[0]))
        opt = [NONE] + cols

        def pick(label: str, *keys: str) -> str | None:
            g = guess(cols, *keys)
            v = st.selectbox(label, opt, index=opt.index(g) if g else 0)
            return None if v == NONE else v

        course_col = pick("Course", "course", "module", "subject", "survey question", "category")
        semester_col = pick("Semester", "semester", "term")
        rating_col = pick("Numeric rating (optional)", "rating", "score")

    side_label("Models")
    tf_ok = transformers_available()
    with sb.expander("AI models", icon=":material/psychology:"):
        s_backend = st.selectbox("Sentiment model", list(SENTIMENT_BACKENDS) if tf_ok else ["classical"],
                                 format_func=SENTIMENT_BACKENDS.get)
        t_backend = st.selectbox("Topic model", list(TOPIC_BACKENDS) if tf_ok else ["classical"],
                                 format_func=TOPIC_BACKENDS.get)
        st.caption("Transformer models download on first use (~1.5 GB) and are slower on CPU." if tf_ok else
                   "Install `requirements-transformers.txt` to enable the Hugging Face models.")

    with sb.expander("LLM summaries (optional)", icon=":material/auto_awesome:"):
        provider = st.selectbox("Provider", ["none", "openai", "anthropic"],
                                format_func={"none": "Off (offline summary)", "openai": "OpenAI",
                                             "anthropic": "Anthropic Claude"}.get)
        api_key = llm_model = None
        if provider != "none":
            api_key = st.text_input("API key (leave empty to use environment variable)", type="password") or None
            llm_model = st.text_input("Model", PROVIDERS[provider]["default_model"])

    with sb.expander("Privacy", icon=":material/shield_person:"):
        names_txt = st.text_area("Extra names to remove (one per line)", placeholder="e.g. staff or student names")
    names = tuple(n.strip() for n in names_txt.splitlines() if n.strip())

    return Settings(source, raw, text_col, course_col, semester_col, rating_col, s_backend, t_backend,
                    provider, api_key, llm_model, names)


def filters(data: pd.DataFrame) -> tuple[pd.DataFrame, list[str]]:
    """Course / semester / language filters. Returns the filtered rows and the semesters in time order."""
    side_label("Filters")
    courses = sorted(data["course"].unique())
    semesters = sorted(data["semester"].unique(), key=semester_key)
    langs = sorted(data["language"].unique())
    sel_courses = st.sidebar.multiselect("Courses", courses, default=courses)
    sel_sem = st.sidebar.multiselect("Semesters", semesters, default=semesters)
    sel_lang = st.sidebar.multiselect("Languages", langs, default=langs, format_func=lambda x: LANGUAGES.get(x, x))
    df = data[data.course.isin(sel_courses) & data.semester.isin(sel_sem) & data.language.isin(sel_lang)]
    return df, semesters
