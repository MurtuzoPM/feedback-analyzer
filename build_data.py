"""Convert the hand-labelled text files into CSVs and build a realistic demo survey export.

    python build_data.py
"""
import random

import pandas as pd

from fa.config import CHALLENGE_CSV, DATA_DIR, HELDOUT_CSV, LABELLED_CSV, SAMPLE_SURVEY_CSV
from fa.public_data import PUBLIC_CSV, load_public


def read_raw(path, with_difficulty=False):
    rows = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip() or line.startswith("#"):
            continue
        if with_difficulty:
            lang, sent, topic, diff, text = line.split("|", 4)
        else:
            (lang, sent, topic, text), diff = line.split("|", 3), None
        row = {"text": text.strip(), "language": lang, "sentiment": sent, "topic": topic}
        if diff:
            row["difficulty"] = diff
        rows.append(row)
    return pd.DataFrame(rows)


# Each course has its own "personality" so the dashboard shows different stories.
COURSES = {
    "COMP3071 Artificial Intelligence": {"teaching": (0.6, 0.25), "materials": (0.5, 0.2), "workload": (0.15, 0.6),
                                         "assessment": (0.4, 0.3), "facilities": (0.3, 0.5)},
    "COMP2041 Databases": {"teaching": (0.2, 0.6), "materials": (0.25, 0.55), "workload": (0.5, 0.2),
                           "assessment": (0.3, 0.5), "facilities": (0.5, 0.2)},
    "MATH1010 Calculus I": {"teaching": (0.55, 0.2), "materials": (0.4, 0.3), "workload": (0.3, 0.4),
                            "assessment": (0.15, 0.65), "facilities": (0.2, 0.6)},
    "ENGL1001 Academic English": {"teaching": (0.7, 0.1), "materials": (0.6, 0.15), "workload": (0.55, 0.15),
                                  "assessment": (0.5, 0.2), "facilities": (0.3, 0.4)},
}
TOPIC_WEIGHTS = {"teaching": 0.3, "materials": 0.2, "workload": 0.2, "assessment": 0.18, "facilities": 0.12}
LANG_WEIGHTS = {"en": 0.45, "ru": 0.33, "tg": 0.22}
RATING = {"positive": [4, 5, 5], "neutral": [3, 3, 4], "negative": [1, 2, 2]}
PII_SUFFIX = {
    "en": [" Contact me at a.karimova@student.example.edu if needed.", " My student ID is 2023104587.",
           " Call me on +992 93 555 12 34.", ""],
    "ru": [" Мой номер +992 93 555 12 34.", " Пишите на r.saidov@student.example.edu.", " Студ. билет 2024100321.", ""],
    "tg": [" Рақами ман +992 90 123 45 67.", " Почтаи ман f.nazarova@student.example.edu.", ""],
}
PII_EN = [("The lecturer", "Dr. Nazarov"), ("The teacher", "Ms. Rahimova"), ("The instructor", "Mr. Saidov")]
PII_RU = [("Преподаватель", "Преподаватель Иванова"), ("Лектор", "Лектор Петров")]
PII_TG = [("Муаллим", "Муаллим Раҳимзода"), ("Омӯзгор", "Омӯзгор Каримова")]


def make_survey(pool: pd.DataFrame, seed: int = 7) -> pd.DataFrame:
    rng = random.Random(seed)
    rows = []
    for course, profile in COURSES.items():
        for semester, n in [("Spring 2026", 45), ("Fall 2026", 60)]:
            for _ in range(n):
                topic = rng.choices(list(TOPIC_WEIGHTS), weights=list(TOPIC_WEIGHTS.values()))[0]
                p_pos, p_neg = profile[topic]
                if semester == "Fall 2026":  # small improvement in the latest semester
                    p_pos, p_neg = min(p_pos + 0.08, 0.9), max(p_neg - 0.08, 0.05)
                r = rng.random()
                sent = "positive" if r < p_pos else "negative" if r < p_pos + p_neg else "neutral"
                lang = rng.choices(list(LANG_WEIGHTS), weights=list(LANG_WEIGHTS.values()))[0]
                cand = pool[(pool.topic == topic) & (pool.sentiment == sent) & (pool.language == lang)]
                text = cand.sample(1, random_state=rng.randint(0, 10**6)).iloc[0]["text"]
                if rng.random() < 0.12:  # inject personal data to demonstrate anonymisation
                    pairs = {"en": PII_EN, "ru": PII_RU, "tg": PII_TG}[lang]
                    for a, b in pairs:
                        if text.startswith(a):
                            text = text.replace(a, b, 1)
                            break
                    text += rng.choice(PII_SUFFIX[lang])
                rows.append({"course": course, "semester": semester, "rating": rng.choice(RATING[sent]),
                             "comment": text})
    df = pd.DataFrame(rows).sample(frac=1, random_state=seed).reset_index(drop=True)
    df.insert(0, "response_id", range(1, len(df) + 1))
    return df


if __name__ == "__main__":
    labelled = read_raw(DATA_DIR / "raw" / "labelled.txt")
    heldout = read_raw(DATA_DIR / "raw" / "heldout.txt")
    labelled.to_csv(LABELLED_CSV, index=False)
    heldout.to_csv(HELDOUT_CSV, index=False)
    survey = make_survey(pd.concat([labelled, heldout]))
    survey.to_csv(SAMPLE_SURVEY_CSV, index=False)
    challenge = read_raw(DATA_DIR / "raw" / "challenge.txt", with_difficulty=True)
    challenge.to_csv(CHALLENGE_CSV, index=False)
    public = load_public()
    public.to_csv(PUBLIC_CSV, index=False)
    print(f"challenge set: {len(challenge)} rows; public dataset: {len(public)} comments from "
          f"{public.student_id.nunique()} students\n{public.groupby(['category', 'sentiment']).size().unstack()}\n")
    print(f"labelled: {len(labelled)} rows\n{labelled.groupby(['language', 'sentiment']).size().unstack()}\n")
    print(f"labelled by topic:\n{labelled.topic.value_counts()}\n")
    print(f"held-out: {len(heldout)} rows; demo survey: {len(survey)} rows")
