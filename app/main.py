
from __future__ import annotations

import json
import logging
import math
from functools import lru_cache
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, ConfigDict, Field, model_validator

from src.predict import FEATURES, predict_order_value


# ==========================================
# Configuration
# ==========================================

ROOT = Path(__file__).resolve().parents[1]

METADATA_PATH = (
    ROOT / "models" / "order_value_regression_metadata.json"
)

logging.basicConfig(level=logging.INFO)

logger = logging.getLogger(__name__)


# ==========================================
# Model Metadata
# ==========================================

@lru_cache(maxsize=1)
def load_metadata() -> dict:

    if not METADATA_PATH.is_file():
        raise FileNotFoundError(
            f"Model metadata not found: {METADATA_PATH}"
        )

    with METADATA_PATH.open("r", encoding="utf-8") as file:
        return json.load(file)


# ==========================================
# Request Schema
# ==========================================

class OrderPredictionRequest(BaseModel):

    model_config = ConfigDict(extra="forbid")

    # Numerical features

    n_items: int = Field(
        ge=1,
        le=6
    )

    n_categories: int = Field(
        ge=1,
        le=6
    )

    weight_g: float = Field(
        ge=100,
        le=155803
    )

    distance_km: float = Field(
        ge=0,
        le=5000
    )

    discount_rate: float = Field(
        ge=0,
        le=0.30
    )

    month: int = Field(
        ge=1,
        le=12
    )

    dow: int = Field(
        ge=0,
        le=6
    )

    hour: int = Field(
        ge=0,
        le=23
    )

    is_weekend: Literal[0, 1]

    same_state: Literal[0, 1]

    # Categorical features

    category: Literal[
        "electronics",
        "fashion",
        "home_goods",
        "toys",
        "furniture",
        "books",
        "auto",
    ]

    segment: Literal[
        "Consumer",
        "Corporate",
        "VIP",
    ]

    state: Literal[
        "CA", "TX", "FL", "NY", "PA",
        "IL", "GA", "CO", "WA", "AZ",
    ]

    seller_state: Literal[
        "CA", "TX", "FL", "NY", "PA",
        "IL", "GA", "CO", "WA", "AZ",
    ]

    # ======================================
    # Feature Consistency Validation
    # ======================================

    @model_validator(mode="after")
    def validate_feature_relationships(self):

        if self.n_categories > self.n_items:
            raise ValueError(
                "n_categories cannot exceed n_items."
            )

        expected_weekend = int(self.dow >= 5)

        if self.is_weekend != expected_weekend:
            raise ValueError(
                "is_weekend must match dow. "
                "Saturday and Sunday are weekends."
            )

        expected_same_state = int(
            self.state == self.seller_state
        )

        if self.same_state != expected_same_state:
            raise ValueError(
                "same_state must match customer state "
                "and seller state."
            )

        return self


# ==========================================
# Response Schema
# ==========================================

class PredictionResponse(BaseModel):

    predicted_order_value: float

    target: str

    model_name: str

    feature_count: int


# ==========================================
# FastAPI Application
# ==========================================

app = FastAPI(
    title="E-Commerce Order Value Prediction API",
    description=(
        "Predict order monetary value using the trained "
        "Random Forest regression model."
    ),
    version="1.0.0",
)


# ==========================================
# Root Endpoint
# ==========================================

@app.get("/", tags=["General"])
def root():

    return {
        "service": "E-Commerce Order Value Prediction API",
        "status": "running",
        "documentation": "/docs",
        "health": "/health",
    }


# ==========================================
# Health Endpoint
# ==========================================

@app.get("/health", tags=["Monitoring"])
def health():

    return {
        "status": "ok",
        "service": "order-value-prediction-api",
    }


# ==========================================
# Model Information Endpoint
# ==========================================

@app.get("/model-info", tags=["Model"])
def model_info():

    try:
        metadata = load_metadata()

    except FileNotFoundError as exc:

        raise HTTPException(
            status_code=503,
            detail="Model metadata is unavailable.",
        ) from exc

    groups = metadata.get("feature_groups", {})

    return {
        "model_name": metadata.get(
            "model_name",
            "Order Value Regression Model",
        ),
        "target": metadata.get(
            "target",
            "order_value",
        ),
        "feature_count": len(FEATURES),
        "features": FEATURES,
        "numerical_features": groups.get("num", []),
        "categorical_features": groups.get("cat", []),
    }


# ==========================================
# Prediction Endpoint
# ==========================================

@app.post(
    "/predict",
    response_model=PredictionResponse,
    tags=["Prediction"],
)
def predict(request: OrderPredictionRequest):

    try:

        # Convert validated input to dictionary
        order_data = request.model_dump()

        # Use the existing prediction module
        prediction = predict_order_value(order_data)

        prediction = float(prediction)

        if not math.isfinite(prediction):
            raise RuntimeError(
                "Model returned a non-finite prediction."
            )

        metadata = load_metadata()

        return PredictionResponse(
            predicted_order_value=prediction,
            target=metadata.get(
                "target",
                "order_value",
            ),
            model_name=metadata.get(
                "model_name",
                "Order Value Regression Model",
            ),
            feature_count=len(FEATURES),
        )

    except (FileNotFoundError, RuntimeError) as exc:

        logger.exception(
            "Prediction model unavailable."
        )

        raise HTTPException(
            status_code=503,
            detail=f"Prediction model unavailable: {exc}",
        ) from exc

    except (ValueError, TypeError) as exc:

        raise HTTPException(
            status_code=422,
            detail=str(exc),
        ) from exc

    except Exception as exc:

        logger.exception(
            "Unexpected prediction error."
        )

        raise HTTPException(
            status_code=500,
            detail="An unexpected prediction error occurred.",
        ) from exc
