"""Downloadable PDF report (fpdf2 + matplotlib). Uses DejaVu fonts so Cyrillic/Tajik quotes render."""
from __future__ import annotations

import io
import re
from datetime import date
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402
from fpdf import FPDF  # noqa: E402

from .config import SENTIMENT_COLORS, TOPIC_LABELS, TOPICS  # noqa: E402
from .recommend import Recommendation  # noqa: E402

FONT_DIRS = [Path("/usr/share/fonts/truetype/dejavu"), Path(__file__).resolve().parent.parent / "assets" / "fonts"]


def _font(name: str) -> str | None:
    for d in FONT_DIRS:
        if (d / name).exists():
            return str(d / name)
    try:
        import matplotlib as mpl
        p = Path(mpl.get_data_path()) / "fonts" / "ttf" / name
        return str(p) if p.exists() else None
    except Exception:
        return None


def topic_chart(df: pd.DataFrame) -> bytes:
    counts = (df.groupby("topic")["sentiment"].value_counts().unstack(fill_value=0)
              .reindex(index=TOPICS, columns=["positive", "neutral", "negative"], fill_value=0))
    fig, ax = plt.subplots(figsize=(7, 2.8), dpi=150)
    left = [0] * len(counts)
    labels = [TOPIC_LABELS[t] for t in counts.index]
    for s in ["positive", "neutral", "negative"]:
        ax.barh(labels, counts[s], left=left, color=SENTIMENT_COLORS[s], label=s.capitalize(), height=0.6)
        left = [a + b for a, b in zip(left, counts[s])]
    ax.invert_yaxis()
    ax.spines[["top", "right"]].set_visible(False)
    ax.set_xlabel("Number of comments")
    ax.legend(frameon=False, ncol=3, loc="lower right", bbox_to_anchor=(1, 1))
    fig.tight_layout()
    buf = io.BytesIO()
    fig.savefig(buf, format="png")
    plt.close(fig)
    return buf.getvalue()


def _plain(md: str) -> str:
    md = re.sub(r"^#+\s*", "", md, flags=re.M)
    md = re.sub(r"^\s*[-*] ", "• ", md, flags=re.M)
    return md.replace("*", "")


def build_pdf(df: pd.DataFrame, title: str, summary_md: str, recs: list[Recommendation], quotes: list) -> bytes:
    pdf = FPDF(format="A4")
    pdf.set_margins(18, 16, 18)
    pdf.set_auto_page_break(True, 16)
    reg, bold = _font("DejaVuSans.ttf"), _font("DejaVuSans-Bold.ttf")
    fam = "Helvetica"
    if reg and bold:
        pdf.add_font("DejaVu", "", reg)
        pdf.add_font("DejaVu", "B", bold)
        fam = "DejaVu"
    pdf.add_page()
    w = pdf.epw

    pdf.set_font(fam, "B", 17)
    pdf.multi_cell(w, 9, "Course Feedback Report", align="L", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font(fam, "", 11)
    pdf.set_text_color(90, 90, 90)
    pdf.multi_cell(w, 6, f"{title}  ·  generated {date.today():%d %b %Y} by Feedback Analyzer", align="L", new_x="LMARGIN", new_y="NEXT")
    pdf.set_text_color(0, 0, 0)
    pdf.ln(3)

    total = len(df)
    kpis = [("Comments", str(total))] + [
        (s.capitalize(), f"{(df.sentiment == s).mean():.0%}" if total else "-") for s in ["positive", "neutral", "negative"]]
    if df["rating"].notna().any():
        kpis.append(("Avg rating", f"{df['rating'].mean():.1f}/5"))
    cw = w / len(kpis)
    pdf.set_font(fam, "B", 14)
    for _, v in kpis:
        pdf.cell(cw, 8, v, align="C")
    pdf.ln(8)
    pdf.set_font(fam, "", 9)
    for k, _ in kpis:
        pdf.cell(cw, 5, k, align="C")
    pdf.ln(9)

    pdf.image(io.BytesIO(topic_chart(df)), w=w)
    pdf.ln(2)

    pdf.set_font(fam, "B", 13)
    pdf.cell(w, 8, "Summary", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font(fam, "", 10)
    for line in _plain(summary_md).splitlines():
        if line.strip():
            pdf.multi_cell(w, 5.5, line.strip(), align="L", new_x="LMARGIN", new_y="NEXT")
        else:
            pdf.ln(2)
    pdf.ln(2)

    if recs:
        pdf.set_font(fam, "B", 13)
        pdf.cell(w, 8, "Prioritised recommendations (rule engine)", new_x="LMARGIN", new_y="NEXT")
        pdf.set_font(fam, "", 10)
        for i, r in enumerate(recs[:8], 1):
            ev = ", ".join(f"#{x}" for x in r.evidence_ids[:8])
            pdf.multi_cell(w, 5.5, f"{i}. [{r.topic_label} – {r.issue}] {r.action}  (evidence: {len(r.evidence_ids)} comments: {ev})", align="L", new_x="LMARGIN", new_y="NEXT")
            pdf.ln(1)

    if quotes:
        pdf.set_font(fam, "B", 13)
        pdf.cell(w, 8, "Representative comments", new_x="LMARGIN", new_y="NEXT")
        pdf.set_font(fam, "", 10)
        for sent, topic, rid, text in quotes:
            pdf.set_text_color(*(46, 139, 87) if sent == "positive" else (209, 73, 91))
            pdf.multi_cell(w, 5.5, f"#{rid} ({TOPIC_LABELS[topic]}, {sent}): “{text}”", align="L", new_x="LMARGIN", new_y="NEXT")
            pdf.set_text_color(0, 0, 0)
            pdf.ln(1)

    pdf.ln(3)
    pdf.set_font(fam, "", 8)
    pdf.set_text_color(110, 110, 110)
    pdf.multi_cell(w, 4.5, "Responsible use: this report is produced automatically from anonymised comments and may contain "
                            "classification errors, especially for Tajik and mixed-language text. It supports teaching "
                            "improvement and must not be used on its own to evaluate or penalise staff. Comment ids link "
                            "back to the original anonymised feedback.")
    return bytes(pdf.output())
