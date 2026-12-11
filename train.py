"""Train the classical sentiment and topic models on all labelled comments.

    python train.py
"""
import joblib
import pandas as pd

from fa.config import LABELLED_CSV, MODEL_DIR
from fa.models import build_classifier, model_path

if __name__ == "__main__":
    df = pd.read_csv(LABELLED_CSV)
    MODEL_DIR.mkdir(exist_ok=True)
    for task, col in [("sentiment", "sentiment"), ("topic", "topic")]:
        model = build_classifier(lexicon=1.0 if task == "sentiment" else 0.0)
        model.fit(df["text"], df[col])
        joblib.dump(model, model_path(task))
        print(f"saved {model_path(task).name}: {len(df)} examples, classes={list(model.classes_)}")
