"""Entrena el modelo propio de CVE (TF-IDF + LogisticRegression) y registra su versionado."""

from __future__ import annotations

from datetime import datetime, timezone
import json
import os
from pathlib import Path
import subprocess
import time

import joblib
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, f1_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline

DATA_PATH = "data/sample_1000.csv"
TRAIN_PATH = Path("data/train.csv")
TEST_PATH = Path("data/test.csv")
MODELS_DIR = Path("models")
TEST_SIZE = 0.20
RANDOM_STATE = 42


def get_git_commit() -> str:
    """Obtiene el hash del commit actual o fallback a variable de entorno."""
    env_sha = os.environ.get("MODEL_VERSION")
    if env_sha and env_sha != "local":
        return env_sha
    try:
        return (
            subprocess.check_output(
                ["git", "rev-parse", "--short", "HEAD"], stderr=subprocess.DEVNULL
            )
            .decode("utf-8")
            .strip()
        )
    except Exception:
        return "unknown"


def clean_cve_dataset(df: pd.DataFrame) -> pd.DataFrame:
    """Limpia el DataFrame de entrenamiento segun los criterios de calidad:

    Precondicion:
        - El DataFrame contiene las columnas 'DESCRIPTION' y 'SEVERITY'.
    """
    cleaned = df.dropna(subset=["DESCRIPTION", "SEVERITY"])
    return cleaned.drop_duplicates(subset=["DESCRIPTION"])


def main() -> None:
    version = f"v{datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')}"
    target_dir = MODELS_DIR / version
    target_dir.mkdir(parents=True, exist_ok=True)

    df = pd.read_csv(DATA_PATH)
    df = clean_cve_dataset(df)

    train_df, test_df = train_test_split(
        df,
        test_size=TEST_SIZE,
        random_state=RANDOM_STATE,
        stratify=df["SEVERITY"],
    )
    TRAIN_PATH.parent.mkdir(parents=True, exist_ok=True)
    train_df.to_csv(TRAIN_PATH, index=False)
    test_df.to_csv(TEST_PATH, index=False)

    pipeline = Pipeline(
        [
            ("tfidf", TfidfVectorizer(max_features=3000, stop_words="english")),
            ("clf", LogisticRegression(class_weight="balanced", max_iter=500)),
        ]
    )

    start_time = time.perf_counter()
    pipeline.fit(train_df["DESCRIPTION"], train_df["SEVERITY"])
    duration = time.perf_counter() - start_time

    y_pred_train = pipeline.predict(train_df["DESCRIPTION"])
    train_f1 = float(
        f1_score(train_df["SEVERITY"], y_pred_train, average="macro", zero_division=0)
    )
    train_acc = float(accuracy_score(train_df["SEVERITY"], y_pred_train))

    y_pred_test = pipeline.predict(test_df["DESCRIPTION"])
    test_f1 = float(
        f1_score(test_df["SEVERITY"], y_pred_test, average="macro", zero_division=0)
    )
    test_acc = float(accuracy_score(test_df["SEVERITY"], y_pred_test))

    artifact = {"model": pipeline, "classes": list(pipeline.classes_)}
    joblib.dump(artifact, target_dir / "model.joblib")
    joblib.dump(artifact, "model.joblib")

    metadata = {
        "model_version": version,
        "git_commit": get_git_commit(),
        "created_at": datetime.now(timezone.utc).isoformat(),
        "duration_seconds": round(duration, 3),
        "split": {"test_size": TEST_SIZE, "random_state": RANDOM_STATE},
        "train_rows": len(train_df),
        "test_rows": len(test_df),
        "metrics": {
            "train": {"macro_f1": round(train_f1, 4), "accuracy": round(train_acc, 4)},
            "test": {"macro_f1": round(test_f1, 4), "accuracy": round(test_acc, 4)},
        },
    }

    with open(target_dir / "metadata.json", "w", encoding="utf-8") as f:
        json.dump(metadata, f, indent=2)

    print(
        f"Modelo entrenado en {duration:.2f}s -> {target_dir}/ "
        f"(train={len(train_df)} F1={train_f1:.4f}, test={len(test_df)} F1={test_f1:.4f})"
    )


if __name__ == "__main__":
    main()
