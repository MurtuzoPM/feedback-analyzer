"""End-to-end analysis pipeline: raw survey table -> analysed table."""
from __future__ import annotations

import pandas as pd

from .config import REVIEW_THRESHOLD, SENTIMENTS, TOPICS
from .models import predict_sentiment, predict_topic
from .preprocess import anonymise, clean_text, detect_language


def prepare(raw: pd.DataFrame, text_col: str, course_col: str | None = None, semester_col: str | None = None,
            rating_col: str | None = None, extra_names: list[str] | None = None) -> pd.DataFrame:
    """Clean, anonymise and language-tag a survey export. Drops empty comments."""
    df = pd.DataFrame({
        "response_id": range(1, len(raw) + 1),
        "course": raw[course_col].astype(str) if course_col else "All responses",
        "semester": raw[semester_col].astype(str) if semester_col else "-",
        "rating": pd.to_numeric(raw[rating_col], errors="coerce") if rating_col else pd.NA,
    })
    if "response_id" in raw.columns:
        df["response_id"] = raw["response_id"].values
    cleaned = raw[text_col].fillna("").map(clean_text)
    anon = cleaned.map(lambda t: anonymise(t, extra_names))
    df["comment"] = [a[0] for a in anon]
    df["pii_removed"] = [a[1] for a in anon]
    df = df[df["comment"].str.split().str.len() >= 1].copy()  # keep one-word answers such as "good"
    df["language"] = df["comment"].map(detect_language)
    return df.reset_index(drop=True)


def analyse(df: pd.DataFrame, sentiment_backend: str = "classical", topic_backend: str = "classical") -> pd.DataFrame:
    """Add sentiment/topic predictions, confidences and a human-review flag."""
    df = df.copy()
    texts = df["comment"].tolist()
    sp = predict_sentiment(texts, sentiment_backend)
    tp = predict_topic(texts, topic_backend)
    df["sentiment"] = [SENTIMENTS[i] for i in sp.argmax(1)]
    df["sentiment_conf"] = sp.max(1).round(3)
    df["topic"] = [TOPICS[i] for i in tp.argmax(1)]
    df["topic_conf"] = tp.max(1).round(3)
    # Second topic when the comment clearly mentions two areas.
    second = tp.argsort(1)[:, -2]
    df["topic_2"] = [TOPICS[j] if tp[i, j] >= 0.30 else "" for i, j in enumerate(second)]
    for i, s in enumerate(SENTIMENTS):
        df[f"p_{s}"] = sp[:, i].round(3)
    df["needs_review"] = (df["sentiment_conf"] < REVIEW_THRESHOLD["sentiment"]) | (df["topic_conf"] < REVIEW_THRESHOLD["topic"])
    return df


def run(raw: pd.DataFrame, text_col: str, **kw) -> pd.DataFrame:
    prep_kw = {k: kw.pop(k) for k in ["course_col", "semester_col", "rating_col", "extra_names"] if k in kw}
    return analyse(prepare(raw, text_col, **prep_kw), **kw)
