"""Train the final classical sentiment and topic models.

Training data = our multilingual labelled comments + the training split (70%) of the
real public dataset. The other 30% stays untouched for testing (see evaluate.py).

    python train.py
"""
import joblib
import pandas as pd

from fa.config import LABELLED_CSV, MODEL_DIR
from fa.models import build_classifier, model_path
from fa.public_data import PUBLIC_CSV, split_public

if __name__ == "__main__":
    ours = pd.read_csv(LABELLED_CSV)
    pub_train, _ = split_public(pd.read_csv(PUBLIC_CSV))
    MODEL_DIR.mkdir(exist_ok=True)
    for task in ["sentiment", "topic"]:
        extra = pub_train if task == "sentiment" else pub_train[pub_train["topic"].fillna("") != ""]
        df = pd.concat([ours, extra], ignore_index=True)
        model = build_classifier(lexicon=1.0 if task == "sentiment" else 0.0)
        model.fit(df["text"], df[task])
        joblib.dump(model, model_path(task))
        print(f"saved {model_path(task).name}: {len(ours)} own + {len(extra)} public = {len(df)} examples")
