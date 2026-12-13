"""Model evaluation tab: reads results/ written by evaluate.py."""
from __future__ import annotations

import json

import pandas as pd
import streamlit as st

from fa.config import RESULTS_DIR
from fa.ui.style import card_title

# metrics.json key -> (task, model, test data)
RESULT_ROWS = {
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
SCORE = st.column_config.NumberColumn(format="%.2f")


def results_table(m: dict) -> pd.DataFrame:
    rows = []
    for key, (task, model, split) in RESULT_ROWS.items():
        if key not in m:
            continue
        r, bl = m[key], m[key]["by_language"]
        rows.append({"task": task, "model": model, "test data": split, "n": r["n"], "accuracy": r["accuracy"],
                     "macro F1": r["macro_f1"], "F1 en": bl.get("en", {}).get("macro_f1"),
                     "F1 ru": bl.get("ru", {}).get("macro_f1"), "F1 tg": bl.get("tg", {}).get("macro_f1")})
    return pd.DataFrame(rows)


def render() -> None:
    path = RESULTS_DIR / "metrics.json"
    if not path.exists():
        st.info("Run `python evaluate.py --transformers` to produce evaluation results.", icon=":material/info:")
        return
    m = json.loads(path.read_text())
    d = m["data"]

    k = st.columns(5)
    k[0].metric("Our labelled comments", d["labelled"], border=True)
    k[1].metric("Held-out test", d["heldout"], border=True)
    k[2].metric("Real public: train / test", f"{d.get('public_train', 0)} / {d.get('public_test', 0)}", border=True)
    k[3].metric("Challenge set", d.get("challenge", 0), border=True)
    k[4].metric("Language detection", f"{m['language_detection_accuracy']:.1%}", border=True)

    with st.container(border=True):
        card_title("Results on data never used for training",
                   "Macro-F1: 1.0 is perfect, 0.33 is guessing. FINAL = trained on our labelled set + the public "
                   "training split; 'Ours only' = our labelled set alone.")
        st.dataframe(results_table(m), hide_index=True, width="stretch", placeholder="–",
                     column_config={c: SCORE for c in ["accuracy", "macro F1", "F1 en", "F1 ru", "F1 tg"]})

    c1, c2 = st.columns([2, 3])
    ch = {k: m[k] for k in ["challenge_final", "challenge_transformer", "challenge_hybrid"] if k in m}
    if ch:
        with c1.container(border=True):
            card_title("Challenge set", "Share correct: sarcasm, mixed sentiment, code-switching")
            st.dataframe(pd.DataFrame(ch).rename(columns=lambda c: c.replace("challenge_", "")).style.format("{:.0%}"),
                         width="stretch")
    err_path = RESULTS_DIR / "error_examples.csv"
    if err_path.exists():
        with c2.container(border=True):
            card_title("Examples of incorrect classifications", "Final sentiment model")
            st.dataframe(pd.read_csv(err_path), hide_index=True, width="stretch", height=260, placeholder="–")

    imgs = sorted(RESULTS_DIR.glob("cm_*.png"))
    if imgs:
        with st.container(border=True):
            card_title("Confusion matrices", "Rows = true label, columns = predicted label")
            for i in range(0, len(imgs), 3):
                for col, img in zip(st.columns(3), imgs[i:i + 3]):
                    col.image(str(img))
