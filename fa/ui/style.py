"""Visual style shared by every page: CSS, the Plotly chart template and small layout helpers."""
from __future__ import annotations

import html

import plotly.graph_objects as go
import plotly.io as pio
import streamlit as st

PRIMARY = "#1f6f8b"
INK = "#1d2b36"
MUTED = "#5b6b78"
GRID = "#e6ebef"
NEUTRAL_BAR = "#4f7f9a"
FONT = "Inter, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif"

CSS = f"""
<style>
.block-container {{ padding-top: 2.2rem; padding-bottom: 3rem; max-width: 1400px; }}
h1, h2, h3 {{ color: {INK}; letter-spacing: -0.01em; }}

/* Page header */
.fa-hero {{ display: flex; justify-content: space-between; align-items: flex-end; gap: 1rem;
            border-bottom: 1px solid {GRID}; padding-bottom: 0.9rem; margin-bottom: 1.2rem; }}
.fa-hero h1 {{ font-size: 1.85rem; margin: 0; padding: 0; }}
.fa-hero p {{ color: {MUTED}; margin: 0.25rem 0 0 0; font-size: 0.98rem; }}
.fa-chips {{ display: flex; flex-wrap: wrap; gap: 0.4rem; justify-content: flex-end; }}
.fa-chip {{ background: #eef4f7; color: {PRIMARY}; border: 1px solid #d5e4eb; border-radius: 999px;
            padding: 0.18rem 0.7rem; font-size: 0.8rem; white-space: nowrap; }}

/* Section titles inside bordered cards */
.fa-card-title {{ font-weight: 600; color: {INK}; font-size: 1.0rem; margin: 0 0 0.1rem 0; }}
.fa-card-sub {{ color: {MUTED}; font-size: 0.84rem; margin: 0 0 0.4rem 0; }}

/* Quoted comments */
.fa-quote {{ border-left: 4px solid var(--c); background: #f8fafb; border-radius: 0 8px 8px 0;
             padding: 0.55rem 0.85rem; margin: 0.45rem 0; }}
.fa-quote .meta {{ color: {MUTED}; font-size: 0.78rem; margin-bottom: 0.15rem; }}

/* Metric cards */
[data-testid="stMetric"] {{ background: #ffffff; }}
[data-testid="stMetricLabel"] p {{ color: {MUTED}; font-size: 0.85rem; }}

/* Sidebar */
[data-testid="stSidebar"] h1 {{ font-size: 1.3rem; }}
.fa-side-label {{ text-transform: uppercase; letter-spacing: 0.06em; font-size: 0.72rem; color: {MUTED};
                  margin: 1.0rem 0 0.2rem 0; font-weight: 600; }}
.fa-footer {{ color: {MUTED}; font-size: 0.8rem; border-top: 1px solid {GRID}; margin-top: 2rem; padding-top: 0.8rem; }}
</style>
"""


def setup_page() -> None:
    """Page config, CSS and the default Plotly template. Call once, first thing in app.py."""
    st.set_page_config(page_title="Feedback Analyzer", page_icon=":material/forum:", layout="wide")
    st.markdown(CSS, unsafe_allow_html=True)
    template = go.layout.Template(pio.templates["plotly_white"])
    template.layout.update(
        font=dict(family=FONT, size=13, color=INK),
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        margin=dict(l=8, r=8, t=12, b=8),
        legend=dict(orientation="h", y=1.08, x=1, xanchor="right", title_text=""),
        hoverlabel=dict(font_family=FONT),
    )
    template.layout.xaxis.update(gridcolor=GRID, zerolinecolor=GRID, title_text="")
    template.layout.yaxis.update(gridcolor=GRID, zerolinecolor=GRID, title_text="")
    pio.templates["fa"] = template
    pio.templates.default = "fa"


def header(title: str, subtitle: str, chips: list[str]) -> None:
    chip_html = "".join(f"<span class='fa-chip'>{html.escape(c)}</span>" for c in chips)
    st.markdown(f"<div class='fa-hero'><div><h1>{html.escape(title)}</h1><p>{html.escape(subtitle)}</p></div>"
                f"<div class='fa-chips'>{chip_html}</div></div>", unsafe_allow_html=True)


def card_title(title: str, subtitle: str = "") -> None:
    sub = f"<p class='fa-card-sub'>{html.escape(subtitle)}</p>" if subtitle else ""
    st.markdown(f"<p class='fa-card-title'>{html.escape(title)}</p>{sub}", unsafe_allow_html=True)


def side_label(text: str) -> None:
    st.sidebar.markdown(f"<p class='fa-side-label'>{html.escape(text)}</p>", unsafe_allow_html=True)


def quote(text: str, meta: str, colour: str) -> None:
    st.markdown(f"<div class='fa-quote' style='--c:{colour}'><div class='meta'>{html.escape(meta)}</div>"
                f"{html.escape(text)}</div>", unsafe_allow_html=True)


def footer() -> None:
    st.markdown("<div class='fa-footer'>Feedback Analyzer · COMP3071 Artificial Intelligence · Feedback Analyzer Group. "
                "A decision-support tool: read results together with the original comments.</div>",
                unsafe_allow_html=True)
