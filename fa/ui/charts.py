"""Plotly figures used by the dashboard. Styling comes from the 'fa' template set in style.setup_page()."""
from __future__ import annotations

import numpy as np
import pandas as pd
import plotly.express as px

from fa.config import LANGUAGES, SENTIMENT_COLORS, SENTIMENTS, TOPIC_LABELS, TOPICS
from fa.ui.style import NEUTRAL_BAR

SENT_ORDER = {"sentiment": SENTIMENTS}


def _finish(fig, height: int, legend: bool = True):
    """Common layout: no axis titles (the card title says what is shown), legend above the plot area."""
    fig.update_layout(height=height, showlegend=legend, legend_title_text="",
                      legend=dict(orientation="h", yanchor="bottom", y=1.0, xanchor="right", x=1),
                      margin=dict(l=8, r=8, t=36 if legend else 8, b=8))
    fig.update_xaxes(title=None)
    fig.update_yaxes(title=None)
    return fig


def sentiment_bar(df: pd.DataFrame, by: str, normalise: bool = False, height: int = 300):
    """Horizontal stacked bars of sentiment per topic or per course."""
    g = df.groupby([by, "sentiment"]).size().reset_index(name="comments")
    if normalise:
        g["share"] = g["comments"] / g.groupby(by)["comments"].transform("sum")
    if by == "topic":
        g["topic"] = g["topic"].map(TOPIC_LABELS)
    fig = px.bar(g, y=by, x="share" if normalise else "comments", color="sentiment", orientation="h",
                 color_discrete_map=SENTIMENT_COLORS, category_orders=SENT_ORDER)
    fig.update_layout(bargap=0.35)
    fig.update_yaxes(categoryorder="total ascending" if not normalise else "category descending")
    if normalise:
        fig.update_xaxes(tickformat=".0%")
    return _finish(fig, height)


def negative_trend(df: pd.DataFrame, semester_order: list[str], height: int = 300):
    t = df.assign(neg=df.sentiment.eq("negative")).groupby(["semester", "topic"])["neg"].mean().reset_index()
    t["topic"] = t["topic"].map(TOPIC_LABELS)
    fig = px.line(t, x="semester", y="neg", color="topic", markers=True,
                  category_orders={"semester": [s for s in semester_order if s in set(t.semester)]})
    fig.update_yaxes(tickformat=".0%")
    return _finish(fig, height)


def language_bar(df: pd.DataFrame, height: int = 300):
    lg = df.language.map(LANGUAGES).value_counts().reset_index()
    lg.columns = ["language", "comments"]
    fig = px.bar(lg, x="language", y="comments", text="comments", color_discrete_sequence=[NEUTRAL_BAR])
    fig.update_traces(textposition="outside", cliponaxis=False)
    fig.update_layout(bargap=0.45)
    return _finish(fig, height, legend=False)


def probability_bar(probs: np.ndarray, task: str, height: int = 220):
    """Probabilities of one prediction. Sentiment keeps its semantic colours; topics use one neutral colour."""
    if task == "sentiment":
        labels, colours = SENTIMENTS, [SENTIMENT_COLORS[s] for s in SENTIMENTS]
    else:
        labels, colours = [TOPIC_LABELS[t] for t in TOPICS], [NEUTRAL_BAR] * len(TOPICS)
    fig = px.bar(x=probs, y=labels, orientation="h", text=[f"{p:.0%}" for p in probs])
    fig.update_traces(marker_color=colours, textposition="outside", cliponaxis=False)
    fig.update_layout(bargap=0.35)
    fig.update_xaxes(range=[0, 1.12], tickformat=".0%")
    fig.update_yaxes(autorange="reversed")
    return _finish(fig, height, legend=False)
