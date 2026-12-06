"""Prepare the synthetic dataset and evaluate fraud models."""

from math import ceil
from pathlib import Path

import joblib
import pandas as pd
from sklearn.metrics import average_precision_score
from sklearn.model_selection import train_test_split


# Price-based fields were excluded after audit because they encode the target.
FEATURE_COLUMNS = [
    "method",
    "channel",
    "payment_hour",
]
TARGET_COLUMN = "is_flagged_fraud"
RANDOM_STATE = 42
TEST_SIZE = 0.2
TOP_FRACTION = 0.01


def load_dataset(project_root):
    """Load clean payments and bookings, join them, and create model features."""
    data_dir = Path(project_root) / "data" / "clean"
    payments = pd.read_csv(data_dir / "payments.csv")
    bookings = pd.read_csv(data_dir / "bookings.csv")

    booking_columns = ["booking_id", "channel"]
    joined = payments.merge(
        bookings[booking_columns],
        on="booking_id",
        how="inner",
        validate="many_to_one",
    )
    if len(joined) != len(payments):
        raise ValueError(
            f"Only {len(joined)} of {len(payments)} payments matched a booking."
        )

    paid_at = pd.to_datetime(joined["paid_at"], errors="coerce")
    joined["payment_hour"] = paid_at.dt.hour
    dataset = joined[FEATURE_COLUMNS + [TARGET_COLUMN]].copy()

    if dataset.isna().any().any():
        missing = dataset.isna().sum()
        missing = missing[missing > 0].to_dict()
        raise ValueError(f"Missing values found in model data: {missing}")
    if not set(dataset[TARGET_COLUMN].unique()).issubset({0, 1}):
        raise ValueError(f"{TARGET_COLUMN} must contain only 0 and 1.")

    dataset[TARGET_COLUMN] = dataset[TARGET_COLUMN].astype(int)
    return dataset


def split_dataset(dataset):
    """Create one reproducible, stratified train/test split."""
    X = dataset[FEATURE_COLUMNS]
    y = dataset[TARGET_COLUMN]
    return train_test_split(
        X,
        y,
        test_size=TEST_SIZE,
        random_state=RANDOM_STATE,
        stratify=y,
    )


def evaluate_model(model, X_test, y_test):
    """Return PR-AUC and precision among the top 1% highest-risk test rows."""
    probabilities = model.predict_proba(X_test)[:, 1]
    k = max(1, ceil(len(y_test) * TOP_FRACTION))
    top_indices = probabilities.argsort()[::-1][:k]
    precision_at_k = float(y_test.iloc[top_indices].mean())
    return {
        "pr_auc": float(average_precision_score(y_test, probabilities)),
        "precision_at_k": precision_at_k,
        "k": k,
    }


def main():
    project_root = Path(__file__).resolve().parents[1]
    model_path = Path(__file__).resolve().with_name("model.joblib")
    if not model_path.is_file():
        raise FileNotFoundError(f"Trained model not found: {model_path}")

    dataset = load_dataset(project_root)
    _, X_test, _, y_test = split_dataset(dataset)
    model = joblib.load(model_path)
    metrics = evaluate_model(model, X_test, y_test)
    print(f"Held-out test rows: {len(y_test)}")
    print(f"Fraud rate in test set (no-skill PR-AUC baseline): {y_test.mean():.4f}")
    print(f"PR-AUC (average precision): {metrics['pr_auc']:.4f}")
    print(f"Precision@{metrics['k']}: {metrics['precision_at_k']:.4f}")


if __name__ == "__main__":
    main()
