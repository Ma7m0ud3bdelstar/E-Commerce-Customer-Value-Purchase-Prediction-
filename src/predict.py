
from __future__ import annotations

import json
from pathlib import Path

import joblib
import mlflow
import mlflow.sklearn
import numpy as np
import pandas as pd


# =========================
# Project Configuration
# =========================

PROJECT_ROOT = Path(__file__).resolve().parents[1]

DB_PATH = PROJECT_ROOT / "mlflow.db"
MODEL_PATH = PROJECT_ROOT / "models" / "order_value_regressor.joblib"
METADATA_PATH = (
    PROJECT_ROOT / "models" / "order_value_regression_metadata.json"
)

TRACKING_URI = f"sqlite:///{DB_PATH.as_posix()}"

MODEL_NAME = "order-value-regressor"
MODEL_ALIAS = "champion"
MODEL_URI = f"models:/{MODEL_NAME}@{MODEL_ALIAS}"


# =========================
# Load Model Metadata
# =========================

if not METADATA_PATH.exists():
    raise FileNotFoundError(
        f"Model metadata not found: {METADATA_PATH}"
    )

with METADATA_PATH.open("r", encoding="utf-8") as file:
    metadata = json.load(file)

FEATURES = metadata["features"]
NUM_FEATURES = metadata["feature_groups"]["num"]
CAT_FEATURES = metadata["feature_groups"]["cat"]

if len(FEATURES) != metadata["n_features"]:
    raise ValueError("Feature count does not match metadata.")

if set(NUM_FEATURES + CAT_FEATURES) != set(FEATURES):
    raise ValueError("Feature groups do not match the feature list.")


# =========================
# Model Loading
# =========================

_model = None


def load_model(reload: bool = False):
    """
    Load the champion model from MLflow Registry.

    If the local MLflow Registry is unavailable,
    fall back to the bundled joblib model.
    """
    global _model

    if _model is not None and not reload:
        return _model

    registry_error = None

    # 1. Try MLflow Registry when its database exists
    if DB_PATH.is_file():
        mlflow.set_tracking_uri(TRACKING_URI)

        try:
            _model = mlflow.sklearn.load_model(MODEL_URI)
            return _model

        except Exception as exc:
            registry_error = exc

    # 2. Fall back to the bundled model
    if MODEL_PATH.is_file():
        _model = joblib.load(MODEL_PATH)
        return _model

    # 3. Neither source is available
    if registry_error is not None:
        raise RuntimeError(
            "Could not load the model from MLflow Registry "
            "or find the fallback joblib file."
        ) from registry_error

    raise FileNotFoundError(
        "Neither a local MLflow database nor a fallback "
        f"model file was found. Expected: {MODEL_PATH}"
    )


# =========================
# Input Validation
# =========================

def _prepare_input(data):
    """
    Validate input and arrange features in the expected order.

    Accepts a dictionary for one order or a DataFrame
    for multiple orders.
    """

    if isinstance(data, dict):
        missing = [col for col in FEATURES if col not in data]

        if missing:
            raise ValueError(
                f"Missing required features: {missing}"
            )

        X = pd.DataFrame(
            [[data[col] for col in FEATURES]],
            columns=FEATURES
        )

        is_single = True

    elif isinstance(data, pd.DataFrame):
        missing = [col for col in FEATURES if col not in data.columns]

        if missing:
            raise ValueError(
                f"Missing required features: {missing}"
            )

        if data.empty:
            raise ValueError("Input DataFrame is empty.")

        X = data.loc[:, FEATURES].copy()
        is_single = False

    else:
        raise TypeError(
            "Input must be a dictionary or pandas DataFrame."
        )

    for col in NUM_FEATURES:
        try:
            X[col] = pd.to_numeric(X[col], errors="raise")
        except (ValueError, TypeError) as exc:
            raise ValueError(
                f"Feature '{col}' must contain numeric values."
            ) from exc

    return X, is_single


# =========================
# Prediction
# =========================

def predict_order_value(data):
    """
    Predict order value using the registered or fallback model.

    Returns a float for one order and a Series for multiple orders.
    """

    X, is_single = _prepare_input(data)

    model = load_model()

    predictions = np.asarray(model.predict(X), dtype=float)

    if is_single:
        return float(predictions[0])

    return pd.Series(
        predictions,
        index=X.index,
        name="predicted_order_value"
    )
