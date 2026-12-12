"""Public real-world dataset: student feedback from a university in North India (Kaggle, English).

The original Excel file has one row per student and, for each of 6 survey
questions, a label column (-1 negative, 0 neutral, 1 positive) followed by a
free-text answer column. We reshape it to one comment per row and map the
survey questions to our topics where a clear match exists.
"""
from __future__ import annotations

import pandas as pd
from sklearn.model_selection import GroupShuffleSplit

from .config import DATA_DIR

PUBLIC_XLSX = DATA_DIR / "external" / "finalDataset0.2.xlsx"
PUBLIC_CSV = DATA_DIR / "public_university_feedback.csv"

LABEL_MAP = {-1: "negative", 0: "neutral", 1: "positive"}
# Survey question -> our topic. Lab work and extracurricular activities have no
# clean equivalent in our 5 topics, so they are used for sentiment only.
CATEGORY_TOPIC = {
    "teaching": "teaching",
    "coursecontent": "materials",
    "examination": "assessment",
    "library_facilities": "facilities",
    "labwork": "",
    "extracurricular": "",
}
CATEGORY_NAMES = {
    "teaching": "Teaching", "coursecontent": "Course content", "examination": "Examination",
    "labwork": "Lab work", "library_facilities": "Library facilities", "extracurricular": "Extracurricular",
}


def load_public(path=PUBLIC_XLSX) -> pd.DataFrame:
    """Return one labelled comment per row: student_id, category, topic, sentiment, text."""
    wide = pd.read_excel(path)
    cols = list(wide.columns)
    rows = []
    for i in range(0, len(cols) - 1, 2):
        label_col, text_col = cols[i], cols[i + 1]
        cat = str(label_col).strip().lower()
        for sid, (lab, txt) in enumerate(zip(wide[label_col], wide[text_col]), start=1):
            if pd.isna(lab) or pd.isna(txt) or not str(txt).strip():
                continue
            rows.append({"student_id": sid, "category": CATEGORY_NAMES.get(cat, cat),
                         "topic": CATEGORY_TOPIC.get(cat, ""), "sentiment": LABEL_MAP[int(lab)],
                         "text": " ".join(str(txt).split()), "language": "en"})
    return pd.DataFrame(rows)


def split_public(df: pd.DataFrame, test_size: float = 0.3, seed: int = 42):
    """Train/test split where identical texts (e.g. many 'good') never appear on both sides."""
    groups = df["text"].str.lower().str.strip(" .!")
    gss = GroupShuffleSplit(n_splits=1, test_size=test_size, random_state=seed)
    tr, te = next(gss.split(df, groups=groups))
    return df.iloc[tr].reset_index(drop=True), df.iloc[te].reset_index(drop=True)
