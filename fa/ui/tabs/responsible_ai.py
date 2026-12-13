"""Responsible AI tab: how the tool protects students and staff."""
from __future__ import annotations

import streamlit as st

PRINCIPLES = [
    (":material/shield_person:", "Anonymity first",
     "E-mails, phone numbers, student IDs and names (after titles such as *Dr.*, *преподаватель*, *муаллим*, plus "
     "any names you list in the sidebar) are removed *before* any model or external API sees the text."),
    (":material/translate:", "Uneven accuracy across languages",
     "The models are measured separately for English, Russian and Tajik (see *Model evaluation*). Tajik is a "
     "low-resource language, so its results are less reliable."),
    (":material/person_check:", "Human in the loop",
     "Low-confidence predictions are flagged for review; every summary and recommendation links back to the "
     "original (anonymised) comment ids."),
    (":material/volunteer_activism:", "Support, not judgement",
     "The analyzer is designed to help lecturers improve courses. It must not be used on its own to evaluate, rank "
     "or punish staff."),
    (":material/balance:", "Bias",
     "Survey respondents are self-selected, and sentiment models may treat polite criticism as neutral or sarcasm "
     "as positive. Read results together with response rates and numeric ratings."),
    (":material/cloud_off:", "External LLMs are optional",
     "With the LLM switched off, all processing stays on this computer."),
]


def render() -> None:
    st.subheader("Responsible use of this tool")
    for row in range(0, len(PRINCIPLES), 3):
        for col, (icon, title, text) in zip(st.columns(3), PRINCIPLES[row:row + 3]):
            with col.container(border=True, height="stretch"):
                st.markdown(f"#### {icon} {title}")
                st.markdown(text)
