"""Overview tab: headline numbers and the four main charts."""
from __future__ import annotations

import pandas as pd
import streamlit as st

from fa.config import SENTIMENTS
from fa.ui import charts
from fa.ui.style import card_title


def render(df: pd.DataFrame, semesters: list[str]) -> None:
    k = st.columns(6)
    k[0].metric("Comments analysed", f"{len(df):,}", border=True)
    k[1].metric("Positive", f"{(df.sentiment == 'positive').mean():.0%}", border=True)
    k[2].metric("Negative", f"{(df.sentiment == 'negative').mean():.0%}", border=True)
    k[3].metric("Avg rating", f"{df.rating.mean():.2f}" if df.rating.notna().any() else "–", border=True)
    k[4].metric("Personal data removed", int(df.pii_removed.sum()), border=True,
                help="E-mails, phone numbers, student IDs and names removed before analysis.")
    k[5].metric("Flagged for review", int(df.needs_review.sum()), border=True,
                help="Low-confidence predictions that a person should check.")

    c1, c2 = st.columns(2)
    with c1.container(border=True):
        card_title("What students talk about", "Number of comments per topic, split by sentiment")
        st.plotly_chart(charts.sentiment_bar(df, "topic"), width="stretch")
    with c2.container(border=True):
        card_title("Sentiment by course", "Share of positive, neutral and negative comments")
        st.plotly_chart(charts.sentiment_bar(df, "course", normalise=True), width="stretch")

    c3, c4 = st.columns(2)
    with c3.container(border=True):
        card_title("Negative comments over time", "Share of negative comments per topic and semester")
        if df.semester.nunique() > 1:
            st.plotly_chart(charts.negative_trend(df, semesters), width="stretch")
        else:
            st.info("Map a semester column (sidebar → Column mapping) to see trends over time.", icon=":material/info:")
    with c4.container(border=True):
        card_title("Languages", "Detected by our rule-based language detector")
        st.plotly_chart(charts.language_bar(df), width="stretch")

    if df.rating.notna().any():
        agree = df.groupby("sentiment")["rating"].mean().reindex(SENTIMENTS)
        st.caption("Sanity check – average numeric rating per predicted sentiment: " +
                   " · ".join(f"{s}: {v:.2f}" for s, v in agree.items() if pd.notna(v)) +
                   ". If the AI works, positive comments should come with higher ratings.")
