"""Evaluate all models and write results/metrics.json plus confusion-matrix charts.

    python evaluate.py              # classical models only (fast)
    python evaluate.py --transformers   # also XLM-RoBERTa sentiment, zero-shot topics and hybrid

Protocol
  1. 5-fold stratified cross-validation of the classical models on the labelled set.
  2. Train on the full labelled set, test on the separate held-out set (written in a different style).
  3. Transformer models need no training, so they are tested on labelled + held-out data.
All results are also broken down by language.
"""
import argparse
import json

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from sklearn.metrics import accuracy_score, confusion_matrix, f1_score  # noqa: E402
from sklearn.model_selection import StratifiedKFold, cross_val_predict  # noqa: E402

from fa.config import HELDOUT_CSV, LABELLED_CSV, RESULTS_DIR, SENTIMENTS, TOPICS  # noqa: E402
from fa.models import build_classifier  # noqa: E402
from fa.preprocess import detect_language  # noqa: E402


def scores(y_true, y_pred, langs) -> dict:
    y_true, y_pred, langs = map(np.asarray, (y_true, y_pred, langs))
    out = {"n": int(len(y_true)), "accuracy": round(accuracy_score(y_true, y_pred), 3),
           "macro_f1": round(f1_score(y_true, y_pred, average="macro"), 3), "by_language": {}}
    for lang in ["en", "ru", "tg"]:
        m = langs == lang
        if m.any():
            out["by_language"][lang] = {"n": int(m.sum()), "accuracy": round(accuracy_score(y_true[m], y_pred[m]), 3),
                                        "macro_f1": round(f1_score(y_true[m], y_pred[m], average="macro"), 3)}
    return out


def plot_cm(y_true, y_pred, labels, title, path):
    cm = confusion_matrix(y_true, y_pred, labels=labels)
    fig, ax = plt.subplots(figsize=(4.2, 3.6), dpi=150)
    ax.imshow(cm, cmap="Blues")
    ax.set_xticks(range(len(labels)), labels, rotation=35, ha="right", fontsize=8)
    ax.set_yticks(range(len(labels)), labels, fontsize=8)
    for i in range(len(labels)):
        for j in range(len(labels)):
            ax.text(j, i, cm[i, j], ha="center", va="center", fontsize=8,
                    color="white" if cm[i, j] > cm.max() / 2 else "black")
    ax.set_xlabel("Predicted")
    ax.set_ylabel("True")
    ax.set_title(title, fontsize=9)
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def main(use_transformers: bool):
    lab = pd.read_csv(LABELLED_CSV)
    held = pd.read_csv(HELDOUT_CSV)
    RESULTS_DIR.mkdir(exist_ok=True)
    res = {"data": {"labelled": len(lab), "heldout": len(held)}}

    # Language detection accuracy (rule-based)
    all_ = pd.concat([lab, held])
    det = all_["text"].map(detect_language)
    res["language_detection_accuracy"] = round(float((det == all_["language"]).mean()), 3)

    skf = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
    held_pred = held.copy()
    for task in ["sentiment", "topic"]:
        labels = SENTIMENTS if task == "sentiment" else TOPICS
        strat = lab[task] + "_" + lab["language"]
        make = (lambda: build_classifier(lexicon=1.0)) if task == "sentiment" else build_classifier
        cv_pred = cross_val_predict(make(), lab["text"], lab[task], cv=skf.split(lab, strat))
        res[f"{task}_classical_cv"] = scores(lab[task], cv_pred, lab["language"])
        plot_cm(lab[task], cv_pred, labels, f"{task.capitalize()} – classical, 5-fold CV",
                RESULTS_DIR / f"cm_{task}_classical_cv.png")

        model = make().fit(lab["text"], lab[task])
        pred = model.predict(held["text"])
        held_pred[f"{task}_classical"] = pred
        res[f"{task}_classical_heldout"] = scores(held[task], pred, held["language"])
        if task == "sentiment":  # ablation: TF-IDF only, without the lexicon features
            abl_cv = cross_val_predict(build_classifier(), lab["text"], lab[task], cv=skf.split(lab, strat))
            res["sentiment_tfidf_only_cv"] = scores(lab[task], abl_cv, lab["language"])
            abl = build_classifier().fit(lab["text"], lab[task]).predict(held["text"])
            res["sentiment_tfidf_only_heldout"] = scores(held[task], abl, held["language"])
        majority = lab[task].mode()[0]
        res[f"{task}_majority_baseline_heldout"] = scores(held[task], [majority] * len(held), held["language"])

    if use_transformers:
        from fa.models import predict_sentiment, predict_topic
        both = pd.concat([lab.assign(split="labelled"), held.assign(split="heldout")], ignore_index=True)
        cache = RESULTS_DIR / "transformer_cache.npz"
        if cache.exists():  # transformer inference is slow on CPU; reuse earlier predictions
            z = np.load(cache)
            tp, zp = z["tp"], z["zp"]
        else:
            print("running XLM-RoBERTa sentiment…", flush=True)
            tp = predict_sentiment(both["text"].tolist(), "transformer")
            print("running zero-shot topics…", flush=True)
            zp = predict_topic(both["text"].tolist(), "zeroshot")
            np.savez(cache, tp=tp, zp=zp)
        both["sentiment_transformer"] = [SENTIMENTS[i] for i in tp.argmax(1)]
        both["topic_zeroshot"] = [TOPICS[i] for i in zp.argmax(1)]
        for split, g in both.groupby("split"):
            res[f"sentiment_transformer_{split}"] = scores(g["sentiment"], g["sentiment_transformer"], g["language"])
            res[f"topic_zeroshot_{split}"] = scores(g["topic"], g["topic_zeroshot"], g["language"])
        plot_cm(both["sentiment"], both["sentiment_transformer"], SENTIMENTS, "Sentiment – XLM-RoBERTa (all data)",
                RESULTS_DIR / "cm_sentiment_transformer.png")
        plot_cm(both["topic"], both["topic_zeroshot"], TOPICS, "Topic – zero-shot mDeBERTa (all data)",
                RESULTS_DIR / "cm_topic_zeroshot.png")
        # Hybrid on held-out: classical trained on labelled + transformer
        model = build_classifier(lexicon=1.0).fit(lab["text"], lab["sentiment"])
        cp = model.predict_proba(held["text"])[:, [list(model.classes_).index(s) for s in SENTIMENTS]]
        hp = tp[both["split"].to_numpy() == "heldout"]
        held_pred["sentiment_transformer"] = both.loc[both.split == "heldout", "sentiment_transformer"].to_numpy()
        held_pred["topic_zeroshot"] = both.loc[both.split == "heldout", "topic_zeroshot"].to_numpy()
        held_pred["sentiment_hybrid"] = [SENTIMENTS[i] for i in ((cp + hp) / 2).argmax(1)]
        res["sentiment_hybrid_heldout"] = scores(held["sentiment"], held_pred["sentiment_hybrid"], held["language"])

    held_pred.to_csv(RESULTS_DIR / "heldout_predictions.csv", index=False)
    (RESULTS_DIR / "metrics.json").write_text(json.dumps(res, indent=2, ensure_ascii=False))
    print(json.dumps(res, indent=2))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--transformers", action="store_true")
    main(ap.parse_args().transformers)
