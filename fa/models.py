"""Sentiment and topic models.

Two families are provided so they can be compared:

* Classical ML: TF-IDF (word 1-2 grams + character 2-5 grams) + logistic
  regression, trained on our own labelled comments. Character n-grams make the
  model robust to the rich morphology of Russian and Tajik.
* Transformers (optional): a multilingual XLM-RoBERTa sentiment model and a
  multilingual zero-shot NLI model (mDeBERTa) for topics, from Hugging Face.

A "hybrid" sentiment backend averages the probabilities of both.
"""
from __future__ import annotations

from functools import lru_cache

import joblib
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import FeatureUnion, Pipeline

from .lexicon import LexiconFeatures
from .config import HF_SENTIMENT_MODEL, HF_ZEROSHOT_MODEL, MODEL_DIR, SENTIMENTS, TOPICS, ZEROSHOT_LABELS


# ----------------------------------------------------------------------------
# Classical models
# ----------------------------------------------------------------------------
def build_classifier(alpha: float = 0.2, lexicon: float = 0.0) -> Pipeline:
    """TF-IDF word + char n-grams (+ optional lexicon features) -> logistic regression."""
    parts = [
        ("word", TfidfVectorizer(analyzer="word", ngram_range=(1, 2), lowercase=True,
                                 sublinear_tf=True, min_df=1, token_pattern=r"(?u)\b\w\w+\b")),
        ("char", TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 5), lowercase=True,
                                 sublinear_tf=True, min_df=1)),
    ]
    if lexicon:
        parts.append(("lexicon", LexiconFeatures(scale=lexicon)))
    clf = LogisticRegression(alpha=alpha, max_iter=3000, class_weight="balanced")
    return Pipeline([("features", FeatureUnion(parts)), ("clf", clf)])


def model_path(task: str):
    return MODEL_DIR / f"{task}_classical.joblib"


@lru_cache(maxsize=4)
def load_classical(task: str) -> Pipeline:
    path = model_path(task)
    if not path.exists():
        raise FileNotFoundError(f"{path} not found. Run `python train.py` first.")
    return joblib.load(path)


def classical_proba(task: str, texts: list[str]) -> tuple[np.ndarray, list[str]]:
    model = load_classical(task)
    return model.predict_proba(texts), list(model.classes_)


def explain_classical(task: str, text: str, label: str, top_k: int = 8) -> list[tuple[str, float]]:
    """Return the word-level features that pushed the model towards `label` (LR coefficient x TF-IDF)."""
    model = load_classical(task)
    union = model.named_steps["features"]
    clf = model.named_steps["clf"]
    class_idx = list(clf.classes_).index(label)
    word_vec = union.transformer_list[0][1]
    x = word_vec.transform([text])
    n_word = len(word_vec.vocabulary_)
    coefs = clf.coef_[class_idx][:n_word]
    names = word_vec.get_feature_names_out()
    contrib = x.multiply(coefs).tocsr()
    pairs = [(names[j], float(contrib[0, j])) for j in contrib.indices]
    pairs.sort(key=lambda p: abs(p[1]), reverse=True)
    return pairs[:top_k]


# ----------------------------------------------------------------------------
# Transformer models (optional, downloaded on first use)
# ----------------------------------------------------------------------------
def transformers_available() -> bool:
    try:
        import transformers  # noqa: F401
        import torch  # noqa: F401
        return True
    except Exception:
        return False


@lru_cache(maxsize=1)
def _hf_sentiment():
    from transformers import pipeline
    return pipeline("text-classification", model=HF_SENTIMENT_MODEL, top_k=None, truncation=True)


@lru_cache(maxsize=1)
def _hf_zeroshot():
    from transformers import pipeline
    return pipeline("zero-shot-classification", model=HF_ZEROSHOT_MODEL)


def transformer_sentiment_proba(texts: list[str]) -> tuple[np.ndarray, list[str]]:
    outputs = _hf_sentiment()(list(texts), batch_size=16)
    probs = np.zeros((len(texts), len(SENTIMENTS)))
    for i, scores in enumerate(outputs):
        for s in scores:
            probs[i, SENTIMENTS.index(s["label"].lower())] = s["score"]
    return probs, list(SENTIMENTS)


def zeroshot_topic_proba(texts: list[str]) -> tuple[np.ndarray, list[str]]:
    descriptions = [ZEROSHOT_LABELS[t] for t in TOPICS]
    outputs = _hf_zeroshot()(list(texts), candidate_labels=descriptions,
                             hypothesis_template="This student comment is about {}.", batch_size=8)
    if isinstance(outputs, dict):
        outputs = [outputs]
    probs = np.zeros((len(texts), len(TOPICS)))
    for i, out in enumerate(outputs):
        for lab, score in zip(out["labels"], out["scores"]):
            probs[i, descriptions.index(lab)] = score
    return probs, list(TOPICS)


def _align(probs: np.ndarray, classes: list[str], order: list[str]) -> np.ndarray:
    return probs[:, [classes.index(c) for c in order]]


# ----------------------------------------------------------------------------
# Public API
# ----------------------------------------------------------------------------
SENTIMENT_BACKENDS = {
    "classical": "Classical ML (TF-IDF + Logistic Regression)",
    "transformer": "Transformer (XLM-RoBERTa, Hugging Face)",
    "hybrid": "Hybrid (average of both)",
}
TOPIC_BACKENDS = {
    "classical": "Classical ML (TF-IDF + Logistic Regression)",
    "zeroshot": "Zero-shot transformer (mDeBERTa NLI)",
}


def predict_sentiment(texts: list[str], backend: str = "classical") -> np.ndarray:
    """Return an (n, 3) probability matrix in SENTIMENTS order."""
    if not texts:
        return np.zeros((0, len(SENTIMENTS)))
    if backend == "classical":
        return _align(*classical_proba("sentiment", texts), SENTIMENTS)
    if backend == "transformer":
        return transformer_sentiment_proba(texts)[0]
    if backend == "hybrid":
        a = _align(*classical_proba("sentiment", texts), SENTIMENTS)
        b = transformer_sentiment_proba(texts)[0]
        return (a + b) / 2
    raise ValueError(f"unknown sentiment backend {backend}")


def predict_topic(texts: list[str], backend: str = "classical") -> np.ndarray:
    """Return an (n, 5) probability matrix in TOPICS order."""
    if not texts:
        return np.zeros((0, len(TOPICS)))
    if backend == "classical":
        return _align(*classical_proba("topic", texts), TOPICS)
    if backend == "zeroshot":
        return zeroshot_topic_proba(texts)[0]
    raise ValueError(f"unknown topic backend {backend}")
