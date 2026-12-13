"""Comments tab: every analysed comment, searchable and filterable."""
from __future__ import annotations

import pandas as pd
import streamlit as st

from fa.config import SENTIMENTS, TOPIC_LABELS, TOPICS

COLUMNS = ["response_id", "course", "semester", "language", "comment", "sentiment", "sentiment_conf",
           "topic", "topic_conf", "topic_2", "needs_review"]


def render(df: pd.DataFrame) -> None:
    f1, f2, f3, f4 = st.columns([1, 1, 2, 1], vertical_alignment="bottom")
    ft = f1.multiselect("Topic", TOPICS, format_func=TOPIC_LABELS.get)
    fs = f2.multiselect("Sentiment", SENTIMENTS)
    q = f3.text_input("Search text", placeholder="e.g. slides, экзамен, синфхона", icon=":material/search:")
    fr = f4.toggle("Only flagged for review")

    view = df
    if ft:
        view = view[view.topic.isin(ft)]
    if fs:
        view = view[view.sentiment.isin(fs)]
    if fr:
        view = view[view.needs_review]
    if q:
        view = view[view.comment.str.contains(q, case=False, regex=False)]

    st.caption(f"{len(view)} of {len(df)} comments")
    st.dataframe(
        view[COLUMNS], hide_index=True, width="stretch", height=540,
        column_config={
            "response_id": st.column_config.TextColumn("id", width="small"),
            "comment": st.column_config.TextColumn("comment", width="large"),
            "sentiment_conf": st.column_config.ProgressColumn("sentiment conf.", min_value=0, max_value=1,
                                                              format="percent"),
            "topic_conf": st.column_config.ProgressColumn("topic conf.", min_value=0, max_value=1, format="percent"),
            "topic_2": st.column_config.TextColumn("2nd topic"),
            "needs_review": st.column_config.CheckboxColumn("review?"),
        })
