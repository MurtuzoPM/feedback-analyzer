"""Try-a-comment tab: run every AI component on one comment and explain the result."""
from __future__ import annotations

import pandas as pd
import streamlit as st

from fa.config import LANGUAGES, SENTIMENTS, TOPIC_LABELS, TOPICS
from fa.models import explain_classical, predict_sentiment, predict_topic
from fa.preprocess import anonymise, clean_text, detect_language
from fa.recommend import matching_rules
from fa.ui import charts
from fa.ui.sidebar import Settings
from fa.ui.style import card_title

EXAMPLES = {
    "(choose an example)": "",
    "English": "Dr. Karimov explains well, but the slides are full of text and uploaded too late.",
    "Russian": "Задания каждый день, а оценки ждём месяцами без комментариев.",
    "Tajik": "Синфхона хеле хунук аст ва проектор кор намекунад.",
}


def render(cfg: Settings) -> None:
    st.write("Type any comment in English, Russian or Tajik to see how each AI component handles it.")
    c1, c2 = st.columns([1, 3])
    ex = c1.selectbox("Example", list(EXAMPLES))
    text = c2.text_area("Comment", EXAMPLES[ex], height=90)
    if not text.strip():
        return

    clean, n_pii = anonymise(clean_text(text))
    lang = detect_language(clean)
    sp = predict_sentiment([clean], cfg.sentiment_backend)[0]
    tp = predict_topic([clean], cfg.topic_backend)[0]
    s_lab, t_lab = SENTIMENTS[sp.argmax()], TOPICS[tp.argmax()]

    a, b, c = st.columns(3)
    a.metric("Language (rule-based)", LANGUAGES[lang], border=True)
    b.metric("Sentiment", s_lab, f"{sp.max():.0%} confidence", delta_color="off", delta_arrow="off", border=True)
    c.metric("Topic", TOPIC_LABELS[t_lab], f"{tp.max():.0%} confidence", delta_color="off", delta_arrow="off",
             border=True)
    if n_pii:
        st.info(f"Anonymised text: {clean}", icon=":material/shield_person:")

    p1, p2 = st.columns(2)
    with p1.container(border=True):
        card_title("Sentiment probabilities")
        st.plotly_chart(charts.probability_bar(sp, "sentiment"), width="stretch")
    with p2.container(border=True):
        card_title("Topic probabilities")
        st.plotly_chart(charts.probability_bar(tp, "topic"), width="stretch")

    if cfg.sentiment_backend == "classical":
        with st.container(border=True):
            card_title("Why? Words that pushed the classical model", "Positive weight = towards the predicted label")
            e1, e2 = st.columns(2)
            e1.dataframe(pd.DataFrame(explain_classical("sentiment", clean, s_lab), columns=[f"→ {s_lab}", "weight"]),
                         hide_index=True, width="stretch")
            if cfg.topic_backend == "classical":
                e2.dataframe(pd.DataFrame(explain_classical("topic", clean, t_lab), columns=[f"→ {t_lab}", "weight"]),
                             hide_index=True, width="stretch")

    fired = matching_rules(clean, t_lab)
    if s_lab == "negative" and fired:
        with st.container(border=True):
            card_title("Recommendation rules that fire")
            for r in fired:
                st.write(f"- *{r.issue}* → {r.action}")
