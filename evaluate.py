"""Evaluate all models and write results/metrics.json plus confusion-matrix charts.

    python evaluate.py              # classical models only (fast)
    python evaluate.py --transformers   # also XLM-RoBERTa sentiment, zero-shot topics and hybrid

Protocol
  1. Our multilingual labelled set (synthetic): 5-fold stratified cross-validation.
  2. Held-out set (45 comments, en/ru/tg, different style): never used for training.
  3. Real public dataset (Indian university, English): split 70/30 so that identical
     texts never appear in both parts; the 30% test part is never used for training.
  4. Challenge set (18 sarcastic, mixed-sentiment and code-switched comments).
  The FINAL model used by the app is trained on our labelled set + the public 70% split.
  Pre-trained transformers need no training, so they are tested on every set.
All results are also broken down by language; misclassified examples go to results/error_examples.csv.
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

from fa.config import CHALLENGE_CSV, HELDOUT_CSV, LABELLED_CSV, RESULTS_DIR, SENTIMENTS, TOPICS  # noqa: E402
from fa.public_data import PUBLIC_CSV, split_public  # noqa: E402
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


def tf_cached(name, texts, fn):
    """Transformer inference is slow on CPU: cache predictions per dataset, keyed by the exact texts."""
    path = RESULTS_DIR / f"tf_cache_{name}.npz"
    if path.exists():
        z = np.load(path, allow_pickle=True)
        if list(z["texts"]) == list(texts):
            return z["p"]
    print(f"running transformer on {name} ({len(texts)} texts)…", flush=True)
    p = fn(list(texts))
    np.savez(path, p=p, texts=np.array(list(texts), dtype=object))
    return p


def proba(model, texts, order):
    p = model.predict_proba(texts)
    return p[:, [list(model.classes_).index(c) for c in order]]


def main(use_transformers: bool):
    lab = pd.read_csv(LABELLED_CSV)
    held = pd.read_csv(HELDOUT_CSV)
    chal = pd.read_csv(CHALLENGE_CSV)
    pub_tr, pub_te = split_public(pd.read_csv(PUBLIC_CSV))
    pub_te_topic = pub_te[pub_te["topic"].fillna("") != ""]
    pub_tr_topic = pub_tr[pub_tr["topic"].fillna("") != ""]
    long_te_topic = pub_te_topic[pub_te_topic["text"].str.split().str.len() >= 4]
    RESULTS_DIR.mkdir(exist_ok=True)
    res = {"data": {"labelled": len(lab), "heldout": len(held), "challenge": len(chal),
                    "public_train": len(pub_tr), "public_test": len(pub_te),
                    "public_test_topic": len(pub_te_topic), "public_test_topic_long": len(long_te_topic)}}

    # Language detection accuracy (rule-based)
    all_ = pd.concat([lab, held])
    det = all_["text"].map(detect_language)
    res["language_detection_accuracy"] = round(float((det == all_["language"]).mean()), 3)

    skf = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
    held_pred, chal_pred, pub_pred = held.copy(), chal.copy(), pub_te.copy()
    final = {}
    for task in ["sentiment", "topic"]:
        labels = SENTIMENTS if task == "sentiment" else TOPICS
        lex = 1.0 if task == "sentiment" else 0.0
        make = lambda: build_classifier(lexicon=lex)  # noqa: E731
        strat = lab[task] + "_" + lab["language"]

        # (a) Synthetic multilingual data only: CV + held-out + real public data
        cv_pred = cross_val_predict(make(), lab["text"], lab[task], cv=skf.split(lab, strat))
        res[f"{task}_classical_cv"] = scores(lab[task], cv_pred, lab["language"])
        plot_cm(lab[task], cv_pred, labels, f"{task.capitalize()} – ours, 5-fold CV", RESULTS_DIR / f"cm_{task}_classical_cv.png")
        model = make().fit(lab["text"], lab[task])
        held_pred[f"{task}_classical"] = model.predict(held["text"])
        res[f"{task}_classical_heldout"] = scores(held[task], held_pred[f"{task}_classical"], held["language"])
        pt = pub_te if task == "sentiment" else pub_te_topic
        res[f"{task}_classical_public"] = scores(pt[task], model.predict(pt["text"]), pt["language"])
        if task == "topic":
            res["topic_classical_public_long"] = scores(long_te_topic[task], model.predict(long_te_topic["text"]), long_te_topic["language"])
        if task == "sentiment":  # ablation: TF-IDF only, without the lexicon features
            abl_cv = cross_val_predict(build_classifier(), lab["text"], lab[task], cv=skf.split(lab, strat))
            res["sentiment_tfidf_only_cv"] = scores(lab[task], abl_cv, lab["language"])
            abl = build_classifier().fit(lab["text"], lab[task]).predict(held["text"])
            res["sentiment_tfidf_only_heldout"] = scores(held[task], abl, held["language"])
        majority = lab[task].mode()[0]
        res[f"{task}_majority_baseline_heldout"] = scores(held[task], [majority] * len(held), held["language"])
        pub_major = (pub_tr if task == "sentiment" else pub_tr_topic)[task].mode()[0]
        res[f"{task}_majority_baseline_public"] = scores(pt[task], [pub_major] * len(pt), pt["language"])

        # (b) Public data only (English): shows why our multilingual data is needed
        ptr = pub_tr if task == "sentiment" else pub_tr_topic
        m_pub = make().fit(ptr["text"], ptr[task])
        res[f"{task}_publiconly_heldout"] = scores(held[task], m_pub.predict(held["text"]), held["language"])
        res[f"{task}_publiconly_public"] = scores(pt[task], m_pub.predict(pt["text"]), pt["language"])

        # (c) FINAL model = ours + public training split (this is what the app uses)
        comb = pd.concat([lab, ptr], ignore_index=True)
        m_fin = make().fit(comb["text"], comb[task])
        final[task] = m_fin
        held_pred[f"{task}_final"] = m_fin.predict(held["text"])
        chal_pred[f"{task}_final"] = m_fin.predict(chal["text"])
        res[f"{task}_final_heldout"] = scores(held[task], held_pred[f"{task}_final"], held["language"])
        p_fin = m_fin.predict(pt["text"])
        res[f"{task}_final_public"] = scores(pt[task], p_fin, pt["language"])
        if task == "sentiment":
            pub_pred["sentiment_final"] = p_fin
            plot_cm(pt[task], p_fin, labels, "Sentiment – final model, real public test", RESULTS_DIR / "cm_sentiment_final_public.png")
            plot_cm(held[task], held_pred["sentiment_final"], labels, "Sentiment – final model, held-out (en/ru/tg)",
                    RESULTS_DIR / "cm_sentiment_final_heldout.png")
        else:
            res["topic_final_public_long"] = scores(long_te_topic[task], m_fin.predict(long_te_topic["text"]), long_te_topic["language"])
            plot_cm(held[task], held_pred["topic_final"], labels, "Topic – final model, held-out (en/ru/tg)",
                    RESULTS_DIR / "cm_topic_final_heldout.png")

    # Challenge set: accuracy per difficulty type (final model)
    res["challenge_final"] = {d: round(float((g["sentiment"] == g["sentiment_final"]).mean()), 3)
                              for d, g in chal_pred.groupby("difficulty")}

    if use_transformers:
        from fa.models import predict_sentiment, predict_topic
        tp_lab = tf_cached("labelled_sentiment", lab["text"], lambda t: predict_sentiment(t, "transformer"))
        tp_held = tf_cached("heldout_sentiment", held["text"], lambda t: predict_sentiment(t, "transformer"))
        tp_pub = tf_cached("public_sentiment", pub_te["text"], lambda t: predict_sentiment(t, "transformer"))
        tp_chal = tf_cached("challenge_sentiment", chal["text"], lambda t: predict_sentiment(t, "transformer"))
        zp_lab = tf_cached("labelled_topic", lab["text"], lambda t: predict_topic(t, "zeroshot"))
        zp_held = tf_cached("heldout_topic", held["text"], lambda t: predict_topic(t, "zeroshot"))
        zp_pub = tf_cached("public_topic", pub_te_topic["text"], lambda t: predict_topic(t, "zeroshot"))
        lab_tr = [SENTIMENTS[i] for i in tp_lab.argmax(1)]
        held_pred["sentiment_transformer"] = [SENTIMENTS[i] for i in tp_held.argmax(1)]
        held_pred["topic_zeroshot"] = [TOPICS[i] for i in zp_held.argmax(1)]
        res["sentiment_transformer_labelled"] = scores(lab["sentiment"], lab_tr, lab["language"])
        res["sentiment_transformer_heldout"] = scores(held["sentiment"], held_pred["sentiment_transformer"], held["language"])
        res["sentiment_transformer_public"] = scores(pub_te["sentiment"], [SENTIMENTS[i] for i in tp_pub.argmax(1)], pub_te["language"])
        res["topic_zeroshot_labelled"] = scores(lab["topic"], [TOPICS[i] for i in zp_lab.argmax(1)], lab["language"])
        res["topic_zeroshot_heldout"] = scores(held["topic"], held_pred["topic_zeroshot"], held["language"])
        zs_pub = np.array([TOPICS[i] for i in zp_pub.argmax(1)])
        res["topic_zeroshot_public"] = scores(pub_te_topic["topic"], zs_pub, pub_te_topic["language"])
        long_mask = (pub_te_topic["text"].str.split().str.len() >= 4).to_numpy()
        res["topic_zeroshot_public_long"] = scores(long_te_topic["topic"], zs_pub[long_mask], long_te_topic["language"])
        plot_cm(pd.concat([lab["sentiment"], held["sentiment"]]), lab_tr + list(held_pred["sentiment_transformer"]), SENTIMENTS,
                "Sentiment – XLM-RoBERTa (labelled + held-out)", RESULTS_DIR / "cm_sentiment_transformer.png")
        plot_cm(pd.concat([lab["topic"], held["topic"]]), [TOPICS[i] for i in zp_lab.argmax(1)] + list(held_pred["topic_zeroshot"]),
                TOPICS, "Topic – zero-shot mDeBERTa (labelled + held-out)", RESULTS_DIR / "cm_topic_zeroshot.png")
        # Hybrid = final classical model + XLM-RoBERTa (average of probabilities), as in the app
        for name, df, tp, out in [("heldout", held, tp_held, held_pred), ("public", pub_te, tp_pub, pub_pred), ("challenge", chal, tp_chal, chal_pred)]:
            hyb = [SENTIMENTS[i] for i in ((proba(final["sentiment"], df["text"], SENTIMENTS) + tp) / 2).argmax(1)]
            out["sentiment_hybrid"] = hyb
            out["sentiment_transformer"] = [SENTIMENTS[i] for i in tp.argmax(1)]
            if name != "challenge":
                res[f"sentiment_hybrid_{name}"] = scores(df["sentiment"], hyb, df["language"])
        for col in ["sentiment_transformer", "sentiment_hybrid"]:
            res[f"challenge_{col.split('_')[1]}"] = {d: round(float((g["sentiment"] == g[col]).mean()), 3)
                                                    for d, g in chal_pred.groupby("difficulty")}

    # Misclassified examples for error analysis (final model)
    errs = []
    for src, df in [("held-out", held_pred), ("challenge", chal_pred), ("public test", pub_pred)]:
        wrong = df[df["sentiment"] != df["sentiment_final"]]
        for r in wrong.itertuples():
            errs.append({"source": src, "language": r.language, "difficulty": getattr(r, "difficulty", ""),
                         "text": r.text, "true": r.sentiment, "predicted": r.sentiment_final})
    pd.DataFrame(errs).to_csv(RESULTS_DIR / "error_examples.csv", index=False)
    held_pred.to_csv(RESULTS_DIR / "heldout_predictions.csv", index=False)
    chal_pred.to_csv(RESULTS_DIR / "challenge_predictions.csv", index=False)
    (RESULTS_DIR / "metrics.json").write_text(json.dumps(res, indent=2, ensure_ascii=False))
    print(json.dumps(res, indent=2))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--transformers", action="store_true")
    main(ap.parse_args().transformers)
