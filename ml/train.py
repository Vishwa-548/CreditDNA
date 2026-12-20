"""
Train Logistic Regression, Random Forest, and XGBoost on the real SBA
national loan dataset (ml/data/SBAnational.csv) to predict loan default
risk. Saves the best model + preprocessing pipeline to ml/models/.

Run: python ml/train.py
"""
import json
import os
from datetime import datetime, timezone

import joblib
import numpy as np
import xgboost as xgb
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score, confusion_matrix, f1_score, precision_score,
    recall_score, roc_auc_score,
)
from sklearn.model_selection import StratifiedKFold, cross_val_score, train_test_split
from sklearn.preprocessing import OneHotEncoder, StandardScaler

try:
    from .preprocess import load_clean, DATA_PATH
    from .feature_engineering import (
        engineer_dataset_features, dataset_row_to_model_input,
        NUMERIC_FEATURES, CATEGORICAL_FEATURES,
    )
except ImportError:
    from preprocess import load_clean, DATA_PATH
    from feature_engineering import (
        engineer_dataset_features, dataset_row_to_model_input,
        NUMERIC_FEATURES, CATEGORICAL_FEATURES,
    )

MODELS_DIR = os.path.join(os.path.dirname(__file__), "models")
os.makedirs(MODELS_DIR, exist_ok=True)

RANDOM_STATE = 42


def build_preprocessor() -> ColumnTransformer:
    return ColumnTransformer(
        transformers=[
            ("num", StandardScaler(), NUMERIC_FEATURES),
            ("cat", OneHotEncoder(handle_unknown="ignore"), CATEGORICAL_FEATURES),
        ]
    )


def load_training_data():
    print(f"Loading {DATA_PATH} ...")
    df = load_clean()
    df = engineer_dataset_features(df)
    X = dataset_row_to_model_input(df)
    y = df["default"].values
    print(f"Rows after cleaning: {len(df):,} | default rate: {y.mean():.2%}")
    return X, y


def evaluate(name, model, X_test, y_test) -> dict:
    y_pred = model.predict(X_test)
    y_proba = model.predict_proba(X_test)[:, 1]
    cm = confusion_matrix(y_test, y_pred)
    metrics = {
        "accuracy": round(accuracy_score(y_test, y_pred), 4),
        "precision": round(precision_score(y_test, y_pred), 4),
        "recall": round(recall_score(y_test, y_pred), 4),
        "f1": round(f1_score(y_test, y_pred), 4),
        "roc_auc": round(roc_auc_score(y_test, y_proba), 4),
        "confusion_matrix": {
            "true_negative": int(cm[0, 0]), "false_positive": int(cm[0, 1]),
            "false_negative": int(cm[1, 0]), "true_positive": int(cm[1, 1]),
        },
    }
    print(f"\n{name}:")
    for k, v in metrics.items():
        print(f"  {k}: {v}")
    return metrics


def train():
    X, y = load_training_data()
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=RANDOM_STATE, stratify=y
    )
    print(f"Train: {len(X_train):,} | Test: {len(X_test):,}")

    neg, pos = np.bincount(y_train)
    scale_pos_weight = neg / pos

    preprocessor = build_preprocessor()
    preprocessor.fit(X_train)
    joblib.dump(preprocessor, os.path.join(MODELS_DIR, "preprocessor.joblib"))

    X_train_t = preprocessor.transform(X_train)
    X_test_t = preprocessor.transform(X_test)

    models = {
        "logistic_regression": LogisticRegression(
            max_iter=1000, class_weight="balanced", random_state=RANDOM_STATE
        ),
        "random_forest": RandomForestClassifier(
            n_estimators=200, max_depth=12, class_weight="balanced",
            random_state=RANDOM_STATE, n_jobs=-1,
        ),
        "xgboost": xgb.XGBClassifier(
            n_estimators=300, max_depth=6, learning_rate=0.1,
            scale_pos_weight=scale_pos_weight, random_state=RANDOM_STATE,
            eval_metric="logloss", n_jobs=-1, verbosity=0,
        ),
    }

    cv = StratifiedKFold(n_splits=3, shuffle=True, random_state=RANDOM_STATE)
    results = {}
    for name, model in models.items():
        print(f"\n{'='*60}\nTraining {name}...")
        cv_scores = cross_val_score(model, X_train_t, y_train, cv=cv, scoring="roc_auc", n_jobs=-1)
        model.fit(X_train_t, y_train)
        metrics = evaluate(name, model, X_test_t, y_test)
        metrics["cv_roc_auc_mean"] = round(float(cv_scores.mean()), 4)
        metrics["cv_roc_auc_std"] = round(float(cv_scores.std()), 4)
        print(f"  CV ROC-AUC: {cv_scores.mean():.4f} +/- {cv_scores.std():.4f}")
        results[name] = metrics
        joblib.dump(model, os.path.join(MODELS_DIR, f"{name}.joblib"))

    best_name = max(results, key=lambda n: results[n]["roc_auc"])
    print(f"\n{'='*60}\nBest model (by test ROC-AUC): {best_name} ({results[best_name]['roc_auc']})")

    import shutil
    shutil.copy2(
        os.path.join(MODELS_DIR, f"{best_name}.joblib"),
        os.path.join(MODELS_DIR, "best_model.joblib"),
    )

    class_dist = {
        "train": {"no_default": int((y_train == 0).sum()), "default": int((y_train == 1).sum())},
        "test": {"no_default": int((y_test == 0).sum()), "default": int((y_test == 1).sum())},
    }

    meta = {
        "dataset": "SBAnational.csv",
        "dataset_source": "U.S. Small Business Administration (SBA) 7(a)/504 guaranteed loan program, historical loan performance (Kaggle: 'Should This Loan Be Approved or Denied?')",
        "training_date": datetime.now(timezone.utc).isoformat(),
        "n_records": int(len(X)),
        "n_train": int(len(X_train)),
        "n_test": int(len(X_test)),
        "target": "default (1 = charged off/defaulted, 0 = paid in full)",
        "numeric_features": NUMERIC_FEATURES,
        "categorical_features": CATEGORICAL_FEATURES,
        "class_distribution": class_dist,
        "best_model": best_name,
        "results": results,
        "model_version": "v2.0-msme",
    }
    with open(os.path.join(MODELS_DIR, "model_metadata.json"), "w") as f:
        json.dump(meta, f, indent=2)
    print(f"Models + metadata saved to {MODELS_DIR}")
    return meta


if __name__ == "__main__":
    train()
