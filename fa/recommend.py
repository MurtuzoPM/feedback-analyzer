"""Rule-based recommendation engine (a small expert system).

Each rule links a topic and a set of multilingual keyword stems to a concrete,
actionable suggestion. Rules fire on *negative* comments; a recommendation's
priority grows with how many students raised the issue and how negative the
topic is overall. Every recommendation keeps the ids of its evidence comments
so staff can always read the original feedback.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import pandas as pd

from .config import TOPIC_LABELS


@dataclass
class Rule:
    topic: str
    issue: str
    keywords: list[str]
    action: str


RULES: list[Rule] = [
    # Teaching
    Rule("teaching", "Pace too fast", ["fast", "rush", "pace", "quickly", "быстр", "темп", "тороп", "тез ", "шитоб", "суръат"],
         "Slow the pace: start each lecture with a 3-minute recap and pause for short check-for-understanding questions."),
    Rule("teaching", "Unclear explanations", ["confus", "unclear", "unprepared", "never explains", "запутан", "не готов", "печида", "тайёр набуд", "намефаҳмам"],
         "Add worked examples and step-by-step explanations for difficult concepts; collect 'muddiest point' notes after class."),
    Rule("teaching", "Availability and punctuality", ["email", "reply", "available", "cancel", "late", "письм", "отменя", "опаздыва", "паём", "бекор", "дер меояд"],
         "Publish fixed office hours and an e-mail response-time policy; announce cancellations early and schedule make-up sessions."),
    Rule("teaching", "Low engagement", ["boring", "read the slides", "reads the slides", "скучн", "читает слайд", "дилгир", "слайдҳоро мехонад"],
         "Make lectures interactive: fewer read-aloud slides, more questions, live demos and short in-class activities."),
    Rule("teaching", "Attitude towards students", ["dismissive", "rude", "груб", "дағал"],
         "Build an open, respectful questioning culture; consider peer observation of teaching."),
    # Materials
    Rule("materials", "Text-heavy or unclear slides", ["full of text", "text-heavy", "перегруж", "картинки", "пур аз матн", "расмҳо"],
         "Redesign slides: less text per slide, more diagrams, and a one-slide summary for each topic."),
    Rule("materials", "Broken links", ["link", "broken", "ссылк", "пайванд"],
         "Check every Moodle link before the semester starts and fix reported broken resources within 48 hours."),
    Rule("materials", "Outdated or wrong materials", ["outdated", "typo", "mistake", "did not even run", "устар", "ошиб", "кӯҳна", "хатогӣ", "хатогиҳо"],
         "Update code examples and proofread handouts so they match the current lectures."),
    Rule("materials", "Late uploads", ["after the lecture", "too late", "после лекции", "пас аз лексия"],
         "Upload slides and notes at least 24 hours before each class."),
    Rule("materials", "Missing or expensive resources", ["no lecture notes", "no notes", "expensive", "нет вообще", "умуман нест"],
         "Provide free lecture notes or open-access alternatives to the paid textbook."),
    Rule("materials", "Poor recordings", ["sound", "audio", "hear", "звук", "слыш", "садо"],
         "Improve recording quality with a clip-on microphone and check audio before publishing videos."),
    # Workload
    Rule("workload", "Deadline clashes", ["same week", "clash", "piled", "одну неделю", "накопил", "як ҳафта", "ҷамъ шуд"],
         "Coordinate deadlines with other courses and publish one assessment calendar for the whole semester."),
    Rule("workload", "Too much work", ["too much", "every weekend", "every day", "every single day", "unrealistic", "exhausted", "слишком много",
                                       "каждый день", "выгор", "бесконечн", "аз ҳад зиёд", "ҳар рӯз", "хаста", "хоб накардам", "не спал", "slept"],
         "Reduce or merge small tasks and check that expected study hours match the course credits."),
    Rule("workload", "Short or changing deadlines", ["short deadline", "kept changing", "переноси", "иваз мешуданд"],
         "Give at least one week per task and avoid moving deadlines once they are announced."),
    # Assessment
    Rule("assessment", "Exam content not taught", ["never covered", "не проходили", "нагузашта"],
         "Align exam questions with the taught syllabus and publish the list of examinable topics."),
    Rule("assessment", "Inconsistent grading", ["inconsistent", "random", "unfair", "несправедлив", "непонятно за что", "беадолат", "бесабаб"],
         "Use a shared marking rubric and second marking (moderation) for consistent grades."),
    Rule("assessment", "Slow or missing feedback", ["no feedback", "just a number", "zero comments", "months", "без всяких комментар", "без объяснения",
                                                   "шарҳ надоданд", "сабабашро"],
         "Return marks within two weeks with short written feedback explaining deductions."),
    Rule("assessment", "Exams too hard or too long", ["too hard", "unreasonably hard", "too long", "слишком сложн", "не хватило", "душвор", "вақт нарасид"],
         "Calibrate exam length and difficulty, and offer a mock exam beforehand."),
    Rule("assessment", "Short notice", ["announced only", "two days", "за два дня", "ду рӯз пеш"],
         "Announce tests at least one week in advance."),
    Rule("assessment", "Unclear criteria", ["rubric was never", "never explained", "не объяснили", "фаҳмонда нашуданд"],
         "Explain the assessment criteria and rubric in the first week of the course."),
    # Facilities
    Rule("facilities", "Faulty computers or software", ["computer", "pc", "software", "crash", "компьютер", "программ", "компютер", "барномаҳо"],
         "Report faulty lab computers to IT and update lab software before the semester."),
    Rule("facilities", "Unreliable Wi-Fi", ["wi-fi", "wifi", "интернет"],
         "Ask IT to improve Wi-Fi coverage in teaching rooms."),
    Rule("facilities", "Room size or comfort", ["too small", "to stand", "freezing", "heating", "ventilation", "noisy", "маленьк", "холодно", "отоплен",
                                               "хурд", "хунук", "гармидиҳӣ"],
         "Request a larger room and fix heating and ventilation in the teaching space."),
    Rule("facilities", "Projector problems", ["projector", "проектор"],
         "Repair or replace the projector in the teaching room."),
    Rule("facilities", "No power sockets", ["socket", "розетк"],
         "Install power sockets so students can charge laptops."),
]

GENERIC_ACTION = {
    "teaching": "Discuss the teaching feedback with the lecturer and agree on one or two concrete changes.",
    "materials": "Review the course materials with students' comments in mind.",
    "workload": "Review the course workload against its credit value.",
    "assessment": "Review how assessment is designed, marked and fed back.",
    "facilities": "Forward the facility issues to the faculty administration.",
}


@dataclass
class Recommendation:
    topic: str
    issue: str
    action: str
    evidence_ids: list = field(default_factory=list)
    negative_share: float = 0.0
    priority: float = 0.0

    @property
    def topic_label(self) -> str:
        return TOPIC_LABELS[self.topic]


def _matches(text: str, keywords: list[str]) -> bool:
    t = f" {text.lower()} "
    return any(k in t for k in keywords)


def matching_rules(text: str, topic: str) -> list[Rule]:
    """Rules of the given topic whose keywords occur in one comment (used to explain single predictions)."""
    return [r for r in RULES if r.topic == topic and _matches(text, r.keywords)]


def recommend(df: pd.DataFrame, min_mentions: int = 2, min_negative_share: float = 0.25,
              id_col: str = "response_id") -> list[Recommendation]:
    """Generate prioritised recommendations from an analysed DataFrame."""
    recs: list[Recommendation] = []
    for topic, group in df.groupby("topic"):
        neg = group[group["sentiment"] == "negative"]
        share = len(neg) / max(len(group), 1)
        if len(neg) < min_mentions and share < min_negative_share:
            continue
        if len(neg) == 0:
            continue
        unmatched = set(neg[id_col])
        for rule in (r for r in RULES if r.topic == topic):
            hits = neg[neg["comment"].apply(lambda t: _matches(t, rule.keywords))]
            if len(hits) == 0:
                continue
            unmatched -= set(hits[id_col])
            recs.append(Recommendation(topic, rule.issue, rule.action, list(hits[id_col]), share,
                                       priority=len(hits) * (0.5 + share)))
        if len(unmatched) >= min_mentions:
            recs.append(Recommendation(topic, "Other concerns", GENERIC_ACTION[topic], sorted(unmatched), share,
                                       priority=len(unmatched) * (0.5 + share) * 0.8))
    recs.sort(key=lambda r: r.priority, reverse=True)
    return recs


def strengths(df: pd.DataFrame, top_n: int = 3) -> list[tuple[str, int, float]]:
    """Topics students praise most: (topic, positive_count, positive_share)."""
    out = []
    for topic, group in df.groupby("topic"):
        pos = int((group["sentiment"] == "positive").sum())
        if pos:
            out.append((topic, pos, pos / len(group)))
    out.sort(key=lambda x: (x[1], x[2]), reverse=True)
    return out[:top_n]
