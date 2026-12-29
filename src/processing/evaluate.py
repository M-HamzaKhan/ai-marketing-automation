"""Compare the rules with a logistic regression. Run: python -m src.processing.evaluate"""
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (average_precision_score, f1_score, precision_score,
                             recall_score, roc_auc_score)
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from src.ingestion.load_dataset import load_dataset
from src.processing.features import CATEGORICAL_FEATURES, MODEL_FEATURES, NUMERIC_FEATURES
from src.processing.scoring import score_record

ROOT = Path(__file__).resolve().parents[2]
SELECTED_SHARE = 0.20  # each method flags its top 20% for review


def build_model() -> Pipeline:
    prepare = ColumnTransformer([
        ("numeric", StandardScaler(), NUMERIC_FEATURES),
        ("category", OneHotEncoder(handle_unknown="ignore"), CATEGORICAL_FEATURES),
    ])
    return Pipeline([("prepare", prepare),
                     ("model", LogisticRegression(class_weight="balanced", max_iter=1000))])


def metrics(truth: np.ndarray, scores: np.ndarray) -> dict:
    # Ties are broken at random so that file order (which is date order) cannot help.
    order = np.lexsort((np.random.default_rng(0).random(len(scores)), -scores))
    flagged = np.zeros(len(scores), dtype=int)
    flagged[order[:int(len(scores) * SELECTED_SHARE)]] = 1
    return {
        "Precision": precision_score(truth, flagged),
        "Recall": recall_score(truth, flagged),
        "F1": f1_score(truth, flagged),
        "ROC-AUC": roc_auc_score(truth, scores),
        "Average precision": average_precision_score(truth, scores),
    }


def main() -> None:
    data = pd.DataFrame(load_dataset(ROOT / "data" / "raw" / "bank-full.csv").valid)
    target = data["y"].eq("yes").astype(int)
    cut = int(len(data) * 0.75)
    splits = {
        "Random split (stratified 75/25)": train_test_split(
            data.index, test_size=0.25, stratify=target, random_state=42),
        "Time split (train on first 75%, test on last 25%)": (
            data.index[:cut], data.index[cut:]),
    }
    lines = ["# Scoring evaluation", "",
             f"Features: {', '.join(MODEL_FEATURES)}. `duration` and `y` are never inputs.",
             f"Precision, recall and F1 are for the top {SELECTED_SHARE:.0%} of each ranking.",
             ""]
    for title, (train, test) in splits.items():
        model = build_model().fit(data.loc[train, MODEL_FEATURES], target[train])
        results = {
            "Rules": metrics(target[test].to_numpy(), np.array(
                [score_record(r)[0] for r in data.loc[test].to_dict("records")])),
            "Logistic regression": metrics(
                target[test].to_numpy(),
                model.predict_proba(data.loc[test, MODEL_FEATURES])[:, 1]),
        }
        names = list(results["Rules"])
        lines += [f"## {title}", "",
                  f"Positive rate: train {target[train].mean():.1%}, "
                  f"test {target[test].mean():.1%}", "",
                  "| Method | " + " | ".join(names) + " |",
                  "|---" * (len(names) + 1) + "|"]
        lines += [f"| {method} | " + " | ".join(f"{v[n]:.3f}" for n in names) + " |"
                  for method, v in results.items()]
        lines.append("")
    lines += ["## Limitations", "",
              "- The rule weights were set by hand after exploring the whole dataset, so the "
              "rule results on test data are somewhat optimistic.",
              "- The positive rate rises sharply over the file, which is ordered by date.",
              "- Historical data from one bank: a learning demonstration, not a decision system.",
              ""]
    report = "\n".join(lines)
    (ROOT / "docs" / "evaluation.md").write_text(report, encoding="utf-8")
    print(report)


if __name__ == "__main__":
    main()
