"""Draws docs/architecture.png (system pipeline diagram)."""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch  # noqa: E402

INK, MUTED = "#1d2b36", "#5b6b78"
CLASSIC, MODERN, IO = "#e4f1ea", "#e3edf7", "#f1f1f1"
EDGE = {"c": "#2e8b57", "m": "#1f6f8b", "io": "#8a8f94"}

fig, ax = plt.subplots(figsize=(12, 5.6), dpi=200)
ax.set_xlim(0, 12)
ax.set_ylim(-0.45, 5.2)
ax.axis("off")


def box(x, y, w, h, title, sub, kind):
    fill = {"c": CLASSIC, "m": MODERN, "io": IO}[kind]
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.12",
                                fc=fill, ec=EDGE[kind], lw=1.4))
    ax.text(x + w / 2, y + h - 0.27, title, ha="center", va="top", fontsize=10.5, weight="bold", color=INK)
    ax.text(x + w / 2, y + h - 0.62, sub, ha="center", va="top", fontsize=8.3, color=MUTED, linespacing=1.35)


def arrow(x1, y1, x2, y2):
    ax.add_patch(FancyArrowPatch((x1, y1), (x2, y2), arrowstyle="-|>", mutation_scale=13, color=INK, lw=1.2))


# Row 1: ingestion and preprocessing
box(0.2, 3.3, 2.2, 1.5, "Survey export", "CSV / Excel\ncomments + course,\nsemester, rating", "io")
box(2.9, 3.3, 2.6, 1.5, "Pre-processing", "cleaning\nlanguage detection\n(en / ru / tg / mixed)", "c")
box(6.0, 3.3, 2.6, 1.5, "Anonymisation", "regex + title rules:\nnames, e-mails,\nphones, student IDs", "c")
arrow(2.4, 4.05, 2.9, 4.05)
arrow(5.5, 4.05, 6.0, 4.05)

# Row 1 right: models
box(9.25, 3.3, 2.5, 1.5, "Sentiment", "TF-IDF + lexicon + LR\nor XLM-RoBERTa\nor hybrid", "m")
box(9.25, 1.55, 2.5, 1.5, "Topic", "TF-IDF + LR\nor zero-shot mDeBERTa\n(5 topics)", "m")
arrow(8.6, 4.05, 9.25, 4.05)
arrow(8.6, 3.55, 9.25, 2.45)
ax.add_patch(FancyBboxPatch((9.0, 1.35), 2.95, 3.6, boxstyle="round,pad=0.02,rounding_size=0.15",
                            fc="none", ec=MUTED, lw=1.0, ls="--"))
ax.text(10.45, 1.18, "label + confidence per comment", ha="center", fontsize=8, color=MUTED, style="italic")

# Row 2: reasoning and generation
box(6.0, 0.25, 2.6, 1.5, "Recommendation", "expert system:\n25 multilingual rules,\npriority + evidence ids", "c")
box(2.9, 0.25, 2.6, 1.5, "Summarisation", "extractive (TF-IDF centroid)\n+ template, or LLM\n(OpenAI / Claude)", "m")
box(0.2, 0.25, 2.2, 1.5, "Dashboard + PDF", "Streamlit: charts,\ncourse report, review\nflags, explanations", "io")
arrow(9.0, 1.6, 8.6, 1.25)
arrow(6.0, 1.0, 5.5, 1.0)
arrow(2.9, 1.0, 2.4, 1.0)

# Legend
for i, (k, lab) in enumerate([("c", "classical / rule-based AI"), ("m", "machine learning / deep learning"), ("io", "input / output")]):
    ax.add_patch(FancyBboxPatch((0.25 + i * 3.2, -0.35), 0.28, 0.2, boxstyle="round,pad=0.01", fc={"c": CLASSIC, "m": MODERN, "io": IO}[k], ec=EDGE[k]))
    ax.text(0.63 + i * 3.2, -0.25, lab, va="center", fontsize=8.5, color=MUTED)

out = Path(__file__).resolve().parent / "architecture.png"
fig.savefig(out, bbox_inches="tight", facecolor="white")
print(out)
