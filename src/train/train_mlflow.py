from __future__ import annotations

import hashlib
import json
import platform
from pathlib import Path

import joblib
import mlflow
import mlflow.sklearn
import pandas as pd
import sklearn
from mlflow.models import infer_signature
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import GradientBoostingClassifier, RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

ROOT = Path(__file__).resolve().parents[2]
DATA_PATH = ROOT / "data" / "churn_v2.csv"
MODEL_DIR = ROOT / "models"
MODEL_PATH = MODEL_DIR / "best_model.joblib"
METADATA_PATH = MODEL_DIR / "best_model.json"

TARGET = "churn"
NUMERIC_FEATURES = ["tenure_months", "monthly_fee", "support_calls"]
CATEGORICAL_FEATURES = ["contract", "internet_service"]
FEATURES = NUMERIC_FEATURES + CATEGORICAL_FEATURES

TEST_SIZE = 0.2
RANDOM_STATE = 42


def build_pipeline(model):
    preprocessing = ColumnTransformer(
        transformers=[
            ("numeric", StandardScaler(), NUMERIC_FEATURES),
            (
                "categorical",
                OneHotEncoder(handle_unknown="ignore"),
                CATEGORICAL_FEATURES,
            ),
        ]
    )

    return Pipeline(
        steps=[
            ("preprocessing", preprocessing),
            ("classifier", model),
        ]
    )


def get_model_candidates():
    return {
        "logistic_regression": LogisticRegression(
            max_iter=1000,
            class_weight="balanced",
            random_state=RANDOM_STATE,
        ),
        "random_forest": RandomForestClassifier(
            n_estimators=200,
            max_depth=8,
            class_weight="balanced",
            random_state=RANDOM_STATE,
            n_jobs=-1,
        ),
        "gradient_boosting": GradientBoostingClassifier(
            random_state=RANDOM_STATE,
        ),
    }


def main():
    if not DATA_PATH.is_file():
        raise FileNotFoundError(f"Dataset not found: {DATA_PATH}")

    dataset_hash = hashlib.sha256(DATA_PATH.read_bytes()).hexdigest()
    data = pd.read_csv(DATA_PATH)

    required_columns = FEATURES + [TARGET]
    missing = sorted(set(required_columns) - set(data.columns))
    if missing:
        raise ValueError(f"Dataset is missing columns: {missing}")

    if data.empty:
        raise ValueError("Dataset is empty.")

    if data[required_columns].isnull().any().any():
        raise ValueError("Dataset contains missing values in required columns.")

    if not set(data[TARGET].unique()).issubset({0, 1}):
        raise ValueError("The churn target must contain only 0 and 1.")

    X = data[FEATURES].copy()
    y = data[TARGET].astype(int)

    if y.nunique() != 2:
        raise ValueError("The churn target must contain exactly two classes.")

    class_distribution = y.value_counts().sort_index().to_dict()

    X_train, X_test, y_train, y_test = train_test_split(
        X,
        y,
        test_size=TEST_SIZE,
        random_state=RANDOM_STATE,
        stratify=y,
    )

    mlflow.set_tracking_uri(f"sqlite:///{ROOT / 'mlflow.db'}")
    mlflow.set_experiment("customer-churn-prediction")

    results = []

    for model_name, estimator in get_model_candidates().items():
        pipeline = build_pipeline(estimator)

        with mlflow.start_run(run_name=model_name) as run:
            pipeline.fit(X_train, y_train)

            predictions = pipeline.predict(X_test)
            probabilities = pipeline.predict_proba(X_test)[:, 1]

            metrics = {
                "accuracy": float(accuracy_score(y_test, predictions)),
                "precision": float(
                    precision_score(y_test, predictions, zero_division=0)
                ),
                "recall": float(
                    recall_score(y_test, predictions, zero_division=0)
                ),
                "f1": float(f1_score(y_test, predictions, zero_division=0)),
                "roc_auc": float(roc_auc_score(y_test, probabilities)),
            }

            params = {
                "model_name": model_name,
                "test_size": TEST_SIZE,
                "random_state": RANDOM_STATE,
                "dataset_rows": len(data),
                "train_rows": len(X_train),
                "test_rows": len(X_test),
                "dataset_sha256": dataset_hash,
                "features": ",".join(FEATURES),
                "python_version": platform.python_version(),
                "pandas_version": pd.__version__,
                "sklearn_version": sklearn.__version__,
            }

            mlflow.log_params(params)
            mlflow.log_metrics(metrics)

            mlflow.set_tags(
                {
                    "target": TARGET,
                    "experiment_type": "model_comparison",
                    "dataset": DATA_PATH.name,
                }
            )

            signature = infer_signature(X_train, pipeline.predict(X_train))
            mlflow.sklearn.log_model(
                sk_model=pipeline,
                name="model",
                signature=signature,
                input_example=X_train.head(3),
                skops_trusted_types=["sklearn.tree._tree.Tree"],
            )

            results.append(
                {
                    "model_name": model_name,
                    "run_id": run.info.run_id,
                    "metrics": metrics,
                    "pipeline": pipeline,
                }
            )

            print(f"\n{model_name}")
            for metric_name, value in metrics.items():
                print(f"  {metric_name}: {value:.4f}")

    best = max(
        results,
        key=lambda result: (
            result["metrics"]["f1"],
            result["metrics"]["roc_auc"],
        ),
    )

    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    joblib.dump(best["pipeline"], MODEL_PATH)

    metadata = {
        "model_name": best["model_name"],
        "run_id": best["run_id"],
        "selection_metric": "f1",
        "metrics": best["metrics"],
        "features": FEATURES,
        "target": TARGET,
        "dataset": {
            "file": DATA_PATH.name,
            "sha256": dataset_hash,
            "rows": len(data),
            "class_distribution": {
                str(label): int(count)
                for label, count in class_distribution.items()
            },
        },
        "training": {
            "test_size": TEST_SIZE,
            "random_state": RANDOM_STATE,
            "train_rows": len(X_train),
            "test_rows": len(X_test),
        },
    }

    METADATA_PATH.write_text(json.dumps(metadata, indent=2))

    print("\n===== DATASET INFORMATION =====")
    print(f"Rows: {len(data)}")
    print(f"SHA-256: {dataset_hash}")
    print(f"Churn distribution: {class_distribution}")

    print("\n===== BEST CANDIDATE =====")
    print(f"Model: {best['model_name']}")
    print(f"F1: {best['metrics']['f1']:.4f}")
    print(f"ROC-AUC: {best['metrics']['roc_auc']:.4f}")
    print(f"Saved model: {MODEL_PATH}")
    print(f"Saved metadata: {METADATA_PATH}")
    print("\nThis is the best candidate, not yet an approved production champion.")


if __name__ == "__main__":
    main()
