"""Feedback Analyzer – Streamlit dashboard.

    streamlit run app.py
"""
from __future__ import annotations

import json

import pandas as pd
import plotly.express as px
import streamlit as st

from fa.config import (LANGUAGES, RESULTS_DIR, SAMPLE_SURVEY_CSV, SENTIMENT_COLORS, SENTIMENTS, TOPIC_LABELS,
                       TOPICS)
from fa.models import (SENTIMENT_BACKENDS, TOPIC_BACKENDS, explain_classical, predict_sentiment, predict_topic,
                       transformers_available)
from fa.pipeline import analyse, prepare
from fa.public_data import PUBLIC_CSV
from fa.preprocess import anonymise, clean_text, detect_language
from fa.recommend import RULES, _matches, recommend
from fa.report_pdf import build_pdf
from fa.summarize import PROVIDERS, extractive_summary, llm_summary, summary_to_markdown

st.set_page_config(page_title="Feedback Analyzer", layout="wide")
SENT_ORDER = {"sentiment": SENTIMENTS}


# ----------------------------------------------------------------------------
# Helpers
# ----------------------------------------------------------------------------
def guess(cols, *keys):
    for c in cols:
        if any(k in c.lower() for k in keys):
            return c
    return None


@st.cache_data(show_spinner=False)
def read_upload(data: bytes, name: str) -> pd.DataFrame:
    import io
    return pd.read_excel(io.BytesIO(data)) if name.lower().endswith(("xlsx", "xls")) else pd.read_csv(io.BytesIO(data))


@st.cache_data(show_spinner="Running the AI pipeline…")
def run_pipeline(raw: pd.DataFrame, text_col, course_col, semester_col, rating_col, names, s_backend, t_backend):
    df = prepare(raw, text_col, course_col, semester_col, rating_col, list(names))
    return analyse(df, s_backend, t_backend)


def sentiment_bar(df, by, title, normalise=False):
    g = df.groupby([by, "sentiment"]).size().reset_index(name="comments")
    if normalise:
        g["share"] = g["comments"] / g.groupby(by)["comments"].transform("sum")
    if by == "topic":
        g["topic"] = g["topic"].map(TOPIC_LABELS)
    fig = px.bar(g, y=by, x="share" if normalise else "comments", color="sentiment", orientation="h",
                 color_discrete_map=SENTIMENT_COLORS, category_orders=SENT_ORDER, title=title)
    fig.update_layout(height=320, margin=dict(l=10, r=10, t=50, b=10), legend_title_text="", yaxis_title="",
                      legend=dict(orientation="h", y=1.12, x=1, xanchor="right"))
    if normalise:
        fig.update_xaxes(tickformat=".0%", title="share of comments")
    return fig


# ----------------------------------------------------------------------------
# Sidebar: data and model settings
# ----------------------------------------------------------------------------
st.sidebar.title("Feedback Analyzer")
st.sidebar.caption("AI analysis of student course feedback in English, Russian and Tajik")

source = st.sidebar.radio("Data source", ["Sample survey (demo)", "Real public dataset (English)", "Upload CSV / Excel"],
                          help="The public dataset contains real feedback from 185 students at a university in North India (Kaggle).")
if source.startswith("Upload"):
    up = st.sidebar.file_uploader("Survey export", type=["csv", "xlsx", "xls"])
    if up is None:
        st.info("Upload a survey export with one comment per row, or switch to the sample survey.")
        st.stop()
    raw = read_upload(up.getvalue(), up.name)
elif source.startswith("Real public"):
    raw = pd.read_csv(PUBLIC_CSV).rename(columns={"category": "survey question", "sentiment": "human label"})
else:
    raw = pd.read_csv(SAMPLE_SURVEY_CSV)

cols = list(raw.columns)
with st.sidebar.expander("Column mapping", expanded=source.startswith("Upload")):
    none = "(none)"
    text_col = st.selectbox("Comment text", cols, index=cols.index(guess(cols, "comment", "text", "feedback") or cols[0]))
    opt = [none] + cols

    def pick(label, *keys):
        g = guess(cols, *keys)
        v = st.selectbox(label, opt, index=opt.index(g) if g else 0)
        return None if v == none else v
    course_col = pick("Course", "course", "module", "subject", "survey question", "category")
    semester_col = pick("Semester", "semester", "term")
    rating_col = pick("Numeric rating (optional)", "rating", "score")

tf_ok = transformers_available()
with st.sidebar.expander("AI models", expanded=False):
    s_opts = list(SENTIMENT_BACKENDS) if tf_ok else ["classical"]
    t_opts = list(TOPIC_BACKENDS) if tf_ok else ["classical"]
    s_backend = st.selectbox("Sentiment model", s_opts, format_func=SENTIMENT_BACKENDS.get)
    t_backend = st.selectbox("Topic model", t_opts, format_func=TOPIC_BACKENDS.get)
    if not tf_ok:
        st.caption("Install `transformers` and `torch` to enable the Hugging Face models.")
    else:
        st.caption("Transformer models download on first use (~1.5 GB) and are slower on CPU.")

with st.sidebar.expander("LLM summaries (optional)"):
    provider = st.selectbox("Provider", ["none", "openai", "anthropic"],
                            format_func={"none": "Off (offline summary)", "openai": "OpenAI",
                                         "anthropic": "Anthropic Claude"}.get)
    api_key = model_name = None
    if provider != "none":
        api_key = st.text_input("API key (leave empty to use environment variable)", type="password") or None
        model_name = st.text_input("Model", PROVIDERS[provider]["default_model"])

with st.sidebar.expander("Privacy"):
    names_txt = st.text_area("Extra names to remove (one per line)", placeholder="e.g. staff or student names")
names = tuple(n.strip() for n in names_txt.splitlines() if n.strip())

try:
    data = run_pipeline(raw, text_col, course_col, semester_col, rating_col, names, s_backend, t_backend)
except FileNotFoundError as e:
    st.error(f"{e}")
    st.stop()

# Filters
st.sidebar.divider()
st.sidebar.subheader("Filters")
courses = sorted(data["course"].unique())
sel_courses = st.sidebar.multiselect("Courses", courses, default=courses)
def semester_key(s: str):
    """Chronological order for labels like 'Spring 2026' / 'Fall 2026'."""
    parts = str(s).split()
    season = {"spring": 0, "summer": 1, "fall": 2, "autumn": 2, "winter": 3}
    year = next((int(p) for p in parts if p.isdigit()), 0)
    return year, season.get(parts[0].lower(), 9) if parts else 9, str(s)


semesters = sorted(data["semester"].unique(), key=semester_key)
sel_sem = st.sidebar.multiselect("Semesters", semesters, default=semesters)
langs = sorted(data["language"].unique())
sel_lang = st.sidebar.multiselect("Languages", langs, default=langs, format_func=lambda x: LANGUAGES.get(x, x))
df = data[data.course.isin(sel_courses) & data.semester.isin(sel_sem) & data.language.isin(sel_lang)]
if df.empty:
    st.warning("No comments match the filters.")
    st.stop()

# ----------------------------------------------------------------------------
# Main area
# ----------------------------------------------------------------------------
st.title("Student Feedback Analyzer")
tab_over, tab_course, tab_comments, tab_try, tab_eval, tab_ethics = st.tabs(
    ["Overview", "Course report", "Comments", "Try a comment", "Model evaluation", "Responsible AI"])

with tab_over:
    k = st.columns(6)
    k[0].metric("Comments analysed", len(df))
    k[1].metric("Positive", f"{(df.sentiment == 'positive').mean():.0%}")
    k[2].metric("Negative", f"{(df.sentiment == 'negative').mean():.0%}")
    k[3].metric("Avg rating", f"{df.rating.mean():.2f}" if df.rating.notna().any() else "–")
    k[4].metric("Personal data removed", int(df.pii_removed.sum()))
    k[5].metric("Flagged for review", int(df.needs_review.sum()),
                help="Low-confidence predictions that a person should check.")

    c1, c2 = st.columns(2)
    c1.plotly_chart(sentiment_bar(df, "topic", "What students talk about, and how they feel"), use_container_width=True)
    c2.plotly_chart(sentiment_bar(df, "course", "Sentiment by course", normalise=True), use_container_width=True)

    c3, c4 = st.columns(2)
    if df.semester.nunique() > 1:
        t = (df.assign(neg=df.sentiment.eq("negative")).groupby(["semester", "topic"])["neg"].mean().reset_index())
        t["topic"] = t["topic"].map(TOPIC_LABELS)
        fig = px.line(t, x="semester", y="neg", color="topic", markers=True, title="Share of negative comments by semester",
                      category_orders={"semester": [x for x in semesters if x in set(t.semester)]})
        fig.update_layout(height=320, margin=dict(l=10, r=10, t=50, b=10), legend_title_text="")
        fig.update_yaxes(tickformat=".0%", title="")
        c3.plotly_chart(fig, use_container_width=True)
    else:
        c3.info("Add a semester column to see trends over time.")
    lg = df.language.map(LANGUAGES).value_counts().reset_index()
    lg.columns = ["language", "comments"]
    fig = px.bar(lg, x="language", y="comments", title="Comments by detected language", color_discrete_sequence=["#4c72b0"])
    fig.update_layout(height=320, margin=dict(l=10, r=10, t=50, b=10))
    c4.plotly_chart(fig, use_container_width=True)

    if df.rating.notna().any():
        agree = df.groupby("sentiment")["rating"].mean().reindex(SENTIMENTS)
        st.caption("Sanity check – average numeric rating per predicted sentiment: " +
                   " · ".join(f"{s}: {v:.2f}" for s, v in agree.items() if pd.notna(v)) +
                   ". If the AI works, positive comments should come with higher ratings.")

with tab_course:
    course = st.selectbox("Course", ["All selected courses"] + sorted(df.course.unique()))
    cdf = df if course.startswith("All") else df[df.course == course]
    recs = recommend(cdf)
    parts = extractive_summary(cdf, recs, "" if course.startswith("All") else course)
    left, right = st.columns([3, 2])
    with left:
        st.subheader("Summary")
        summary_md = summary_to_markdown(parts, recs)
        if provider != "none":
            key = f"llm::{provider}::{course}::{len(cdf)}"
            if st.button(f"Generate summary with {provider.capitalize()} LLM"):
                with st.spinner("Asking the LLM…"):
                    try:
                        st.session_state[key] = llm_summary(cdf, recs, course, provider, api_key, model_name)
                    except RuntimeError as e:
                        st.error(str(e))
            if key in st.session_state:
                summary_md = st.session_state[key]
                st.caption(f"Generated by {provider} · grounded in the statistics, rule-based recommendations and quoted comment ids")
        st.markdown(summary_md)
        st.subheader("Representative comments")
        for sent, topic, rid, text in parts["quotes"]:
            colour = SENTIMENT_COLORS[sent]
            st.markdown(f"<div style='border-left:4px solid {colour};padding:4px 10px;margin:6px 0'>"
                        f"<b>#{rid}</b> · {TOPIC_LABELS[topic]} · {sent}<br>{text}</div>", unsafe_allow_html=True)
    with right:
        st.subheader("Prioritised recommendations")
        if not recs:
            st.success("No recurring problems detected.")
        for i, r in enumerate(recs[:8], 1):
            with st.expander(f"{i}. {r.topic_label}: {r.issue} ({len(r.evidence_ids)} comments)"):
                st.write(r.action)
                st.caption(f"Priority {r.priority:.1f} · {r.negative_share:.0%} of {r.topic_label.lower()} comments are negative")
                ev = cdf[cdf.response_id.isin(r.evidence_ids)][["response_id", "language", "comment"]]
                st.dataframe(ev, hide_index=True, use_container_width=True)
        pdf = build_pdf(cdf, course, summary_md, recs, parts["quotes"])
        st.download_button("Download PDF report", pdf, file_name=f"feedback_report_{course.split()[0]}.pdf",
                           mime="application/pdf", type="primary")
        st.download_button("Download analysed comments (CSV)", cdf.to_csv(index=False).encode("utf-8"),
                           file_name="analysed_comments.csv", mime="text/csv")

with tab_comments:
    f1, f2, f3, f4 = st.columns([1, 1, 1, 2])
    ft = f1.multiselect("Topic", TOPICS, format_func=TOPIC_LABELS.get)
    fs = f2.multiselect("Sentiment", SENTIMENTS)
    fr = f3.checkbox("Only flagged for review")
    q = f4.text_input("Search text")
    view = df
    if ft:
        view = view[view.topic.isin(ft)]
    if fs:
        view = view[view.sentiment.isin(fs)]
    if fr:
        view = view[view.needs_review]
    if q:
        view = view[view.comment.str.contains(q, case=False, regex=False)]
    st.caption(f"{len(view)} comments")
    st.dataframe(view[["response_id", "course", "semester", "language", "comment", "sentiment", "sentiment_conf",
                       "topic", "topic_conf", "topic_2", "needs_review"]],
                 hide_index=True, use_container_width=True, height=520,
                 column_config={"sentiment_conf": st.column_config.ProgressColumn("sent. conf", min_value=0, max_value=1),
                                "topic_conf": st.column_config.ProgressColumn("topic conf", min_value=0, max_value=1),
                                "comment": st.column_config.TextColumn(width="large")})

with tab_try:
    st.write("Type any comment in English, Russian or Tajik to see how each AI component handles it.")
    examples = {"(choose an example)": "",
                "English": "Dr. Karimov explains well, but the slides are full of text and uploaded too late.",
                "Russian": "Задания каждый день, а оценки ждём месяцами без комментариев.",
                "Tajik": "Синфхона хеле хунук аст ва проектор кор намекунад."}
    ex = st.selectbox("Example", list(examples))
    text = st.text_area("Comment", examples[ex], height=90)
    if text.strip():
        clean, n_pii = anonymise(clean_text(text))
        lang = detect_language(clean)
        sp = predict_sentiment([clean], s_backend)[0]
        tp = predict_topic([clean], t_backend)[0]
        s_lab, t_lab = SENTIMENTS[sp.argmax()], TOPICS[tp.argmax()]
        a, b, c = st.columns(3)
        a.metric("Language (rule-based)", LANGUAGES[lang])
        b.metric("Sentiment", s_lab, f"{sp.max():.0%} confidence", delta_color="off")
        c.metric("Topic", TOPIC_LABELS[t_lab], f"{tp.max():.0%} confidence", delta_color="off")
        if n_pii:
            st.info(f"Anonymised text: {clean}")
        p1, p2 = st.columns(2)
        fig = px.bar(x=sp, y=SENTIMENTS, orientation="h", color=SENTIMENTS, color_discrete_map=SENTIMENT_COLORS,
                     title="Sentiment probabilities")
        fig.update_layout(height=230, showlegend=False, margin=dict(l=10, r=10, t=40, b=10), xaxis_title="", yaxis_title="")
        p1.plotly_chart(fig, use_container_width=True)
        fig = px.bar(x=tp, y=[TOPIC_LABELS[t] for t in TOPICS], orientation="h", title="Topic probabilities",
                     color_discrete_sequence=["#4c72b0"])
        fig.update_layout(height=230, margin=dict(l=10, r=10, t=40, b=10), xaxis_title="", yaxis_title="")
        p2.plotly_chart(fig, use_container_width=True)
        if s_backend == "classical":
            st.markdown("**Why? Words that pushed the classical model** (positive = towards the predicted label)")
            e1, e2 = st.columns(2)
            e1.dataframe(pd.DataFrame(explain_classical("sentiment", clean, s_lab), columns=[f"→ {s_lab}", "weight"]),
                         hide_index=True, use_container_width=True)
            if t_backend == "classical":
                e2.dataframe(pd.DataFrame(explain_classical("topic", clean, t_lab), columns=[f"→ {t_lab}", "weight"]),
                             hide_index=True, use_container_width=True)
        fired = [r for r in RULES if r.topic == t_lab and _matches(clean, r.keywords)]
        if s_lab == "negative" and fired:
            st.markdown("**Recommendation rules that fire:**")
            for r in fired:
                st.write(f"- *{r.issue}* → {r.action}")

with tab_eval:
    path = RESULTS_DIR / "metrics.json"
    if not path.exists():
        st.info("Run `python evaluate.py --transformers` to produce evaluation results.")
    else:
        m = json.loads(path.read_text())
        d = m["data"]
        st.write(f"Our labelled set: **{d['labelled']}** comments (en/ru/tg) · held-out test: **{d['heldout']}** · "
                 f"real public dataset: **{d.get('public_train', 0)}** train / **{d.get('public_test', 0)}** test · "
                 f"challenge set: **{d.get('challenge', 0)}** · language detection accuracy: "
                 f"**{m['language_detection_accuracy']:.1%}**")
        st.caption("Final model = trained on our labelled set + the public training split. "
                   "'Ours only' = trained on our labelled set alone. Test sets are never used for training.")
        rows = []
        names_map = {
            "sentiment_majority_baseline_heldout": ("Sentiment", "Majority-class baseline", "held-out"),
            "sentiment_tfidf_only_heldout": ("Sentiment", "Ours only: TF-IDF + LR (no lexicon)", "held-out"),
            "sentiment_classical_cv": ("Sentiment", "Ours only: TF-IDF + lexicon + LR", "5-fold CV"),
            "sentiment_classical_heldout": ("Sentiment", "Ours only: TF-IDF + lexicon + LR", "held-out"),
            "sentiment_classical_public": ("Sentiment", "Ours only: TF-IDF + lexicon + LR", "real public test"),
            "sentiment_publiconly_heldout": ("Sentiment", "Public data only", "held-out"),
            "sentiment_publiconly_public": ("Sentiment", "Public data only", "real public test"),
            "sentiment_final_heldout": ("Sentiment", "FINAL (ours + public)", "held-out"),
            "sentiment_final_public": ("Sentiment", "FINAL (ours + public)", "real public test"),
            "sentiment_transformer_heldout": ("Sentiment", "XLM-RoBERTa (pre-trained)", "held-out"),
            "sentiment_transformer_public": ("Sentiment", "XLM-RoBERTa (pre-trained)", "real public test"),
            "sentiment_hybrid_heldout": ("Sentiment", "Hybrid (final + XLM-R)", "held-out"),
            "sentiment_hybrid_public": ("Sentiment", "Hybrid (final + XLM-R)", "real public test"),
            "sentiment_majority_baseline_public": ("Sentiment", "Majority-class baseline", "real public test"),
            "topic_majority_baseline_heldout": ("Topic", "Majority-class baseline", "held-out"),
            "topic_classical_cv": ("Topic", "Ours only: TF-IDF + LR", "5-fold CV"),
            "topic_classical_heldout": ("Topic", "Ours only: TF-IDF + LR", "held-out"),
            "topic_final_heldout": ("Topic", "FINAL (ours + public)", "held-out"),
            "topic_final_public_long": ("Topic", "FINAL (ours + public)", "real public test, ≥4 words"),
            "topic_zeroshot_heldout": ("Topic", "Zero-shot mDeBERTa", "held-out"),
            "topic_zeroshot_public_long": ("Topic", "Zero-shot mDeBERTa", "real public test, ≥4 words"),
        }
        for key, (task, model, split) in names_map.items():
            if key in m:
                r = m[key]
                bl = r["by_language"]
                rows.append({"task": task, "model": model, "test data": split, "n": r["n"], "accuracy": r["accuracy"],
                             "macro F1": r["macro_f1"], "F1 en": bl.get("en", {}).get("macro_f1"),
                             "F1 ru": bl.get("ru", {}).get("macro_f1"), "F1 tg": bl.get("tg", {}).get("macro_f1")})
        st.dataframe(pd.DataFrame(rows), hide_index=True, use_container_width=True)
        ch = {k: m[k] for k in ["challenge_final", "challenge_transformer", "challenge_hybrid"] if k in m}
        if ch:
            st.subheader("Challenge set: sarcasm, mixed sentiment, code-switching")
            st.dataframe(pd.DataFrame(ch).rename(columns=lambda c: c.replace("challenge_", "")).style.format("{:.0%}"),
                         use_container_width=True)
        err_path = RESULTS_DIR / "error_examples.csv"
        if err_path.exists():
            st.subheader("Examples of incorrect classifications (final sentiment model)")
            st.dataframe(pd.read_csv(err_path), hide_index=True, use_container_width=True, height=260)
        st.subheader("Confusion matrices")
        imgs = sorted(RESULTS_DIR.glob("cm_*.png"))
        for i in range(0, len(imgs), 3):
            cs = st.columns(3)
            for c, img in zip(cs, imgs[i:i + 3]):
                c.image(str(img))

with tab_ethics:
    st.markdown("""
### Responsible use of this tool
- **Anonymity first.** E-mails, phone numbers, student IDs and names (after titles such as *Dr.*, *преподаватель*,
  *муаллим*, plus any names you list in the sidebar) are removed *before* any model or external API sees the text.
- **Uneven accuracy across languages.** The models are measured separately for English, Russian and Tajik
  (see *Model evaluation*). Tajik is a low-resource language, so its results are less reliable.
- **Human in the loop.** Low-confidence predictions are flagged for review; every summary and recommendation links back
  to the original (anonymised) comment ids.
- **Support, not judgement.** The analyzer is designed to help lecturers improve courses. It must not be used on its own
  to evaluate, rank or punish staff.
- **Bias.** Survey respondents are self-selected, and sentiment models may treat polite criticism as neutral or
  sarcasm as positive. Results should be read together with response rates and numeric ratings.
- **External LLMs are optional.** With the LLM switched off, all processing stays on this computer.
""")
