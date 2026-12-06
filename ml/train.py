"""Train fraud-detection baselines and save the best model."""

from pathlib import Path

import joblib
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedKFold, cross_val_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

if __package__:
    from .evaluate import evaluate_model, load_dataset, split_dataset
else:
    from evaluate import evaluate_model, load_dataset, split_dataset


RANDOM_STATE = 42
NUMERIC_FEATURES = ["payment_hour"]
CATEGORICAL_FEATURES = ["method", "channel"]


def build_preprocessor():
    """Scale numeric columns and one-hot encode categorical columns."""
    return ColumnTransformer(
        transformers=[
            ("numeric", StandardScaler(), NUMERIC_FEATURES),
            ("categorical", OneHotEncoder(handle_unknown="ignore"), CATEGORICAL_FEATURES),
        ]
    )


def build_models():
    """Return the logistic-regression baseline and a random-forest model."""
    return {
        "LogisticRegression": Pipeline(
            steps=[
                ("preprocessor", build_preprocessor()),
                (
                    "classifier",
                    LogisticRegression(
                        class_weight="balanced",
                        max_iter=1000,
                        solver="liblinear",
                        random_state=RANDOM_STATE,
                    ),
                ),
            ]
        ),
        "RandomForest": Pipeline(
            steps=[
                ("preprocessor", build_preprocessor()),
                (
                    "classifier",
                    RandomForestClassifier(
                        n_estimators=300,
                        class_weight="balanced",
                        random_state=RANDOM_STATE,
                        n_jobs=-1,
                    ),
                ),
            ]
        ),
    }


def main():
    project_root = Path(__file__).resolve().parents[1]
    model_path = Path(__file__).resolve().with_name("model.joblib")
    dataset = load_dataset(project_root)
    X_train, X_test, y_train, y_test = split_dataset(dataset)
    X = dataset.drop(columns=["is_flagged_fraud"])
    y = dataset["is_flagged_fraud"]
    prevalence = float(y.mean())
    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=RANDOM_STATE)

    print(f"Dataset rows: {len(dataset)}; fraud cases: {int(y.sum())}")
    print(
        f"Train fraud cases: {int(y_train.sum())}/{len(y_train)}; "
        f"test fraud cases: {int(y_test.sum())}/{len(y_test)}"
    )
    print(f"No-skill PR-AUC baseline (fraud prevalence): {prevalence:.4f}")
    fold_counts = [int(y.iloc[test_index].sum()) for _, test_index in cv.split(X, y)]
    print(f"5-fold validation fraud counts: {fold_counts}")

    models = build_models()
    cv_results = {}
    for model_name, model in models.items():
        scores = cross_val_score(model, X, y, cv=cv, scoring="average_precision")
        cv_results[model_name] = scores
        print(
            f"{model_name} 5-fold PR-AUC (average precision): "
            f"folds={[round(float(score), 6) for score in scores]}, "
            f"mean={scores.mean():.6f}, std={scores.std(ddof=1):.6f}"
        )

    best_name = max(cv_results, key=lambda name: cv_results[name].mean())
    best_model = models[best_name]
    best_model.fit(X_train, y_train)
    best_metrics = evaluate_model(best_model, X_test, y_test)
    print(
        f"{best_name} held-out PR-AUC (average precision)="
        f"{best_metrics['pr_auc']:.6f}, precision@{best_metrics['k']}="
        f"{best_metrics['precision_at_k']:.6f}"
    )
    joblib.dump(best_model, model_path)
    print(f"Best model by cross-validation: {best_name}")
    print(f"Saved model: {model_path}")

    if cv_results[best_name].mean() < 2 * prevalence:
        print("Signal assessment: WEAK - cross-validated PR-AUC is close to prevalence baseline.")
    else:
        print("Signal assessment: cross-validated PR-AUC is meaningfully above baseline.")

    if best_name == "LogisticRegression":
        feature_names = best_model.named_steps["preprocessor"].get_feature_names_out()
        coefficients = best_model.named_steps["classifier"].coef_[0]
        print("Logistic regression coefficients (fit on training split):")
        for feature_name, coefficient in zip(feature_names, coefficients):
            print(f"  {feature_name}: {coefficient:.6f}")


if __name__ == "__main__":
    main()
