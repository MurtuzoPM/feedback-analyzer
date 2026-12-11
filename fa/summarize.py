"""Course-level summaries.

* Extractive + template generation (always available, offline): picks the most
  representative comment for each (topic, sentiment) group by TF-IDF centroid
  similarity, then fills a natural-language template with the statistics.
* LLM generation (optional): sends the statistics, the rule-based
  recommendations and a sample of anonymised comments to an LLM
  (OpenAI or Anthropic) and asks for a short, grounded summary.
"""
from __future__ import annotations

import json
import os
import urllib.error
import urllib.request

import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer

from .config import LANGUAGES, TOPIC_LABELS
from .recommend import Recommendation, strengths


def representative(df: pd.DataFrame, n: int = 1, id_col: str = "response_id") -> pd.DataFrame:
    """Return the n comments closest to the group's TF-IDF centroid (ties broken by confidence)."""
    if len(df) <= n:
        return df
    vec = TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 4), sublinear_tf=True)
    X = vec.fit_transform(df["comment"])
    centroid = np.asarray(X.mean(axis=0))
    sims = (X @ centroid.T).ravel()
    conf = df["sentiment_conf"].to_numpy() if "sentiment_conf" in df else np.ones(len(df))
    score = sims / (sims.max() or 1) + 0.3 * conf
    return df.iloc[np.argsort(-score)[:n]]


def course_stats(df: pd.DataFrame) -> dict:
    total = len(df)
    sent = df["sentiment"].value_counts().to_dict()
    by_topic = (df.groupby("topic")["sentiment"].value_counts().unstack(fill_value=0)
                .reindex(columns=["positive", "neutral", "negative"], fill_value=0))
    return {
        "total": total,
        "positive": int(sent.get("positive", 0)),
        "neutral": int(sent.get("neutral", 0)),
        "negative": int(sent.get("negative", 0)),
        "languages": df["language"].value_counts().to_dict(),
        "by_topic": {t: {k: int(v) for k, v in row.items()} for t, row in by_topic.iterrows()},
        "avg_rating": float(df["rating"].mean()) if "rating" in df and df["rating"].notna().any() else None,
    }


def _pct(a: int, b: int) -> str:
    return f"{round(100 * a / b)}%" if b else "0%"


def extractive_summary(df: pd.DataFrame, recs: list[Recommendation], course: str = "") -> dict:
    """Template-based summary with representative quotes. Returns a dict of text parts."""
    s = course_stats(df)
    total = s["total"]
    if total == 0:
        return {"overview": "No comments to summarise.", "strengths": [], "problems": [], "quotes": []}
    mood = ("mostly positive" if s["positive"] > 0.5 * total else
            "mostly negative" if s["negative"] > 0.5 * total else "mixed")
    langs = ", ".join(f"{LANGUAGES.get(k, k)} ({v})" for k, v in s["languages"].items())
    overview = (f"{total} comments were analysed{' for ' + course if course else ''} ({langs}). "
                f"Overall feedback is {mood}: {_pct(s['positive'], total)} positive, "
                f"{_pct(s['neutral'], total)} neutral and {_pct(s['negative'], total)} negative.")
    if s["avg_rating"] is not None:
        overview += f" The average numeric rating is {s['avg_rating']:.1f}/5."
    most = max(s["by_topic"].items(), key=lambda kv: sum(kv[1].values()))[0]
    overview += f" Students wrote most about {TOPIC_LABELS[most].lower()}."

    strength_lines, quotes = [], []
    for topic, n_pos, share in strengths(df):
        q = representative(df[(df.topic == topic) & (df.sentiment == "positive")]).iloc[0]
        strength_lines.append(f"{TOPIC_LABELS[topic]}: {n_pos} positive comments ({share:.0%} of this topic).")
        quotes.append(("positive", topic, q["response_id"], q["comment"]))

    problem_lines, seen = [], set()
    for r in recs:
        if r.topic in seen or len(problem_lines) >= 3:
            continue
        seen.add(r.topic)
        n_neg = s["by_topic"].get(r.topic, {}).get("negative", 0)
        problem_lines.append(f"{TOPIC_LABELS[r.topic]}: {n_neg} negative comments "
                             f"({r.negative_share:.0%} of this topic); main issue: {r.issue.lower()}.")
        q = representative(df[(df.topic == r.topic) & (df.sentiment == "negative")]).iloc[0]
        quotes.append(("negative", r.topic, q["response_id"], q["comment"]))
    return {"overview": overview, "strengths": strength_lines, "problems": problem_lines, "quotes": quotes}


def summary_to_markdown(parts: dict, recs: list[Recommendation]) -> str:
    md = [parts["overview"], ""]
    if parts["strengths"]:
        md += ["**Main strengths**"] + [f"- {x}" for x in parts["strengths"]] + [""]
    if parts["problems"]:
        md += ["**Main problems**"] + [f"- {x}" for x in parts["problems"]] + [""]
    if recs:
        md += ["**Suggested actions**"] + [f"- {r.action} *(based on {len(r.evidence_ids)} comments)*" for r in recs[:5]]
    return "\n".join(md)


# ----------------------------------------------------------------------------
# LLM summary
# ----------------------------------------------------------------------------
PROVIDERS = {
    "openai": {"env": "OPENAI_API_KEY", "default_model": "gpt-4o-mini"},
    "anthropic": {"env": "ANTHROPIC_API_KEY", "default_model": "claude-haiku-5-5"},
}

SYSTEM_PROMPT = (
    "You help university staff understand anonymous student course feedback. "
    "Write in clear, neutral English. Use only the data provided; never invent facts. "
    "Comments may be in English, Russian or Tajik: understand them but write in English. "
    "Do not judge or blame the lecturer personally; focus on constructive, specific improvements."
)


def build_prompt(df: pd.DataFrame, recs: list[Recommendation], course: str, max_comments: int = 60) -> str:
    s = course_stats(df)
    sample = []
    for (topic, sent), g in df.groupby(["topic", "sentiment"]):
        sample.append(representative(g, n=max(1, max_comments // 15)))
    sample = pd.concat(sample).head(max_comments)
    lines = [f"[#{r.response_id}] ({r.topic}/{r.sentiment}) {r.comment}" for r in sample.itertuples()]
    rule_lines = [f"- {r.topic_label} / {r.issue}: {r.action} (evidence: {len(r.evidence_ids)} comments)" for r in recs[:6]]
    return (
        f"Course: {course or 'all selected courses'}\n"
        f"Statistics (JSON): {json.dumps(s, ensure_ascii=False)}\n\n"
        f"Rule-based recommendations from our expert system:\n" + ("\n".join(rule_lines) or "- none") + "\n\n"
        f"Representative anonymised comments:\n" + "\n".join(lines) + "\n\n"
        "Write the course feedback summary in Markdown with exactly these sections:\n"
        "**Overview** (2-3 sentences with the key numbers), **What students liked** (2-3 bullets), "
        "**Main problems** (2-3 bullets), **Recommended actions** (3-5 concrete, prioritised bullets; you may refine "
        "the rule-based ones). Cite supporting comment ids like [#12]. Keep it under 250 words."
    )


def _post(url: str, headers: dict, body: dict, timeout: int = 60) -> dict:
    req = urllib.request.Request(url, data=json.dumps(body).encode(), headers={"Content-Type": "application/json", **headers})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode())


def llm_summary(df: pd.DataFrame, recs: list[Recommendation], course: str = "", provider: str = "openai",
                api_key: str | None = None, model: str | None = None) -> str:
    """Return a Markdown summary from the chosen LLM. Raises RuntimeError on failure."""
    cfg = PROVIDERS[provider]
    key = api_key or os.environ.get(cfg["env"], "")
    if not key:
        raise RuntimeError(f"No API key: set {cfg['env']} or enter a key in the sidebar.")
    model = model or os.environ.get(f"{provider.upper()}_MODEL") or cfg["default_model"]
    prompt = build_prompt(df, recs, course)
    try:
        if provider == "openai":
            data = _post("https://api.openai.com/v1/chat/completions", {"Authorization": f"Bearer {key}"},
                         {"model": model, "temperature": 0.2, "max_tokens": 700,
                          "messages": [{"role": "system", "content": SYSTEM_PROMPT}, {"role": "user", "content": prompt}]})
            return data["choices"][0]["message"]["content"].strip()
        data = _post("https://api.anthropic.com/v1/messages",
                     {"x-api-key": key, "anthropic-version": "2023-06-01"},
                     {"model": model, "max_tokens": 900, "system": SYSTEM_PROMPT,
                      "messages": [{"role": "user", "content": prompt}]})
        return "".join(b.get("text", "") for b in data["content"]).strip()
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"{provider} API error {e.code}: {e.read().decode()[:300]}") from e
    except (urllib.error.URLError, TimeoutError) as e:
        raise RuntimeError(f"Could not reach the {provider} API: {e}") from e
