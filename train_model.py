"""Train the shipment-delay classifier used by the application.

The saved artifact intentionally matches prediction.py's expected structure:
{"model": estimator, "feature_importances": {feature: importance}}.
"""
from __future__ import annotations

import logging
from pathlib import Path

import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.metrics import accuracy_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import FunctionTransformer
import joblib

from config import DATASET_DIR, DELAY_MODEL_FILE, FEATURES_FOR_DELAY, logger

CATEGORY_MAPS = {
    "Weather": {"Clear": 0, "Rainy": 1, "Storm": 2, "Foggy": 3, "Snowy": 4},
    "Traffic_Level": {"Low": 0, "Medium": 1, "High": 2},
    "Delivery_Priority": {"Low": 0, "Medium": 1, "High": 2},
    "Warehouse_Load": {"Low": 0, "Medium": 1, "High": 2},
}


def preprocess_for_delay(df: pd.DataFrame):
    """Return numeric feature matrix and binary target using API-compatible maps."""
    data = df.copy()
    missing = [column for column in FEATURES_FOR_DELAY + ["Delay_Status"] if column not in data]
    if missing:
        raise ValueError("Dataset is missing required columns: " + ", ".join(missing))
    for column, mapping in CATEGORY_MAPS.items():
        data[column] = data[column].map(mapping)
    X = data[FEATURES_FOR_DELAY].copy()
    for column in FEATURES_FOR_DELAY:
        X[column] = pd.to_numeric(X[column], errors="coerce")
    y = data["Delay_Status"].astype(str).str.strip().str.lower().map({"yes": 1, "no": 0})
    valid = y.notna()
    X, y = X.loc[valid], y.loc[valid].astype(int)
    if X.empty or y.nunique() < 2:
        raise ValueError("Training data must contain both delayed and non-delayed shipments.")
    return X, y


def main():
    dataset_path = DATASET_DIR / "shipment_delay_cleaned.csv"
    if not dataset_path.exists():
        dataset_path = DATASET_DIR / "shipment_delay_dataset.csv"
    if not dataset_path.exists():
        raise FileNotFoundError(f"No training CSV found in {DATASET_DIR}")

    df = pd.read_csv(dataset_path)
    X, y = preprocess_for_delay(df)
    stratify = y if y.value_counts().min() >= 2 else None
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=stratify
    )
    model = Pipeline([
        ("imputer", SimpleImputer(strategy="median")),
        ("classifier", RandomForestClassifier(
            n_estimators=250, max_depth=12, min_samples_leaf=2,
            class_weight="balanced", random_state=42, n_jobs=-1
        )),
    ])
    model.fit(X_train, y_train)
    accuracy = accuracy_score(y_test, model.predict(X_test))
    importances = model.named_steps["classifier"].feature_importances_
    artifact = {
        "model": model,
        "feature_importances": dict(zip(FEATURES_FOR_DELAY, map(float, importances))),
        "accuracy": float(accuracy),
        "features": FEATURES_FOR_DELAY,
    }
    Path(DELAY_MODEL_FILE).parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(artifact, DELAY_MODEL_FILE)
    logger.info("Delay model trained on %s rows; holdout accuracy %.3f", len(X), accuracy)
    return artifact


if __name__ == "__main__":
    main()
