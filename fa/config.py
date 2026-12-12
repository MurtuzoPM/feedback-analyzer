"""Shared constants and paths for the Feedback Analyzer."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
MODEL_DIR = ROOT / "models"
RESULTS_DIR = ROOT / "results"

LABELLED_CSV = DATA_DIR / "labelled_comments.csv"
HELDOUT_CSV = DATA_DIR / "heldout_test.csv"
SAMPLE_SURVEY_CSV = DATA_DIR / "sample_survey.csv"
CHALLENGE_CSV = DATA_DIR / "challenge_set.csv"

SENTIMENTS = ["positive", "neutral", "negative"]
TOPICS = ["teaching", "materials", "workload", "assessment", "facilities"]
LANGUAGES = {"en": "English", "ru": "Russian", "tg": "Tajik", "mixed": "Mixed", "unknown": "Unknown"}

TOPIC_LABELS = {
    "teaching": "Teaching quality",
    "materials": "Course materials",
    "workload": "Workload",
    "assessment": "Assessment",
    "facilities": "Facilities",
}

# Colours used consistently in every chart (sentiment is a fixed semantic mapping).
SENTIMENT_COLORS = {"positive": "#2e8b57", "neutral": "#9aa0a6", "negative": "#d1495b"}

# Predictions below these confidences are flagged for human review.
REVIEW_THRESHOLD = {"sentiment": 0.50, "topic": 0.40}

# Hugging Face models for the optional transformer backend.
HF_SENTIMENT_MODEL = "cardiffnlp/twitter-xlm-roberta-base-sentiment"
HF_ZEROSHOT_MODEL = "MoritzLaurer/mDeBERTa-v3-base-mnli-xnli"
ZEROSHOT_LABELS = {
    "teaching": "the teacher and the quality of teaching",
    "materials": "course materials such as slides, notes and textbooks",
    "workload": "workload, amount of homework and deadlines",
    "assessment": "exams, grading and marks",
    "facilities": "classrooms, computers, Wi-Fi and equipment",
}
