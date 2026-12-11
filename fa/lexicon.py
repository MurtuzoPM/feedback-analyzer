"""Hand-built multilingual sentiment lexicon (classical, knowledge-based AI).

Stems are matched as substrings of lower-cased text, which copes with the rich
word endings of Russian and Tajik. The counts are added as extra features to
the machine-learning model ("hybrid features"), so expert knowledge and
learned statistics work together.
"""
from __future__ import annotations

import re

import numpy as np
from sklearn.base import BaseEstimator, TransformerMixin

POSITIVE = [
    # English
    "excellent", "great", "good", "clear", "helpful", "useful", "enjoy", "interesting", "engaging", "fair",
    "best", "love", "liked", "like ", "thank", "patient", "approachable", "comfortable", "modern", "well ",
    "perfect", "reliable", "fast ", "quick", "manageable", "reasonable", "balanced", "appreciate", "saved",
    "easy", "organised", "organized", "transparent", "realistic", "just right",
    # Russian
    "отличн", "хорош", "понятн", "полезн", "интересн", "спасибо", "удобн", "справедлив", "лучш", "нрав",
    "помог", "доброжелат", "современн", "стабильн", "быстр", "комфортн", "супер",
    "сбалансир", "разумн", "логичн", "подробн",
    # Tajik
    "аъло", "хуб", "фаҳмо", "ташаккур", "қулай", "одилона", "беҳтарин", "шавқовар", "меҳрубон",
    "кӯмак", "муосир", "устувор", "бароҳат", "оқилона", "мувозинат", "муфассал", "осон", "мувофиқ",
]
NEGATIVE = [
    # English
    "bad", "poor", "terrible", "boring", "confus", "unclear", "unfair", "inconsistent", "broken", "outdated",
    "impossible", "too much", "too many", "too hard", "too fast", "too small", "too long", "too late",
    "never", "rarely", "no time", "not ", "n't", "without", "mistake", "typo", "crash", "freezing", "noisy",
    "dim", "exhausted", "rushed", "ignored", "dismissive", "random", "unrealistic", "expensive", "zero ",
    "worst", "hate", "waste", "piled",
    # Russian
    "плох", "ужасн", "скучн", "запутан", "непонятн", "несправедлив", "слишком", "невозможн", "не работа",
    "не отвеча", "не успева", "нет ", "устар", "ошиб", "грубо", "холодно", "тускл", "вылета", "выгор",
    "нереальн", "не хватило", "без ", "отменя", "опаздыва", "ничего не",
    # Tajik
    "бад", "печида", "дилгир", "ғайриимкон", "аз ҳад зиёд", "намекунад", "намедиҳад", "кор намекунанд",
    "кӯҳна", "хато", "дағал", "хунук", "хира", "хаста", "беадолат", "бесабаб", "нест", "набуд", "надоданд", "нарасид", "намефаҳмам", "дер ", "бекор", "қатъ мешавад", "шитоб мекунад",
]
SUGGESTION = [  # suggestions and plain facts are usually labelled neutral
    "could", "would", "please", "it would", "maybe", "about ", "percent", "mostly", "average", "okay",
    "fine", "similar", "some ", "sometimes", "хорошо бы", "хотелось бы", "было бы", "можно ли", "возможно",
    "примерно", "около", "иногда", "обычн", "нормальн", "хуб мешуд", "метавонем", "шояд", "тақрибан",
    "баъзан", "баъзе", "оддӣ", "муқаррарӣ", "мисли", "вале", "but ", "но ", "аммо",
]
_DIGIT = re.compile(r"\d")


def lexicon_counts(text: str) -> list[float]:
    t = f" {text.lower()} "
    pos = sum(t.count(w) for w in POSITIVE)
    neg = sum(t.count(w) for w in NEGATIVE)
    sug = sum(t.count(w) for w in SUGGESTION)
    return [pos, neg, sug, pos - neg, float(bool(_DIGIT.search(t))), float("?" in t)]


class LexiconFeatures(BaseEstimator, TransformerMixin):
    """scikit-learn transformer that turns texts into scaled lexicon counts."""

    def __init__(self, scale: float = 0.5):
        self.scale = scale

    def fit(self, X, y=None):
        return self

    def transform(self, X):
        return np.array([lexicon_counts(x) for x in X]) * self.scale

    def get_feature_names_out(self, input_features=None):
        return np.array(["lex_pos", "lex_neg", "lex_suggestion", "lex_balance", "has_number", "is_question"])
