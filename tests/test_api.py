
import pytest
from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


VALID_ORDER = {
    "n_items": 1,
    "n_categories": 1,
    "weight_g": 225.0,
    "distance_km": 1517.24,
    "discount_rate": 0.0,
    "month": 7,
    "dow": 5,
    "hour": 18,
    "is_weekend": 1,
    "same_state": 0,
    "category": "toys",
    "segment": "Consumer",
    "state": "TX",
    "seller_state": "IL",
}


def test_root_endpoint():

    response = client.get("/")

    assert response.status_code == 200
    assert response.json()["status"] == "running"


def test_health_endpoint():

    response = client.get("/health")

    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_model_info_endpoint():

    response = client.get("/model-info")

    assert response.status_code == 200

    data = response.json()

    assert data["target"] == "order_value"
    assert data["feature_count"] == 14
    assert len(data["numerical_features"]) == 10
    assert len(data["categorical_features"]) == 4


def test_valid_prediction():

    response = client.post(
        "/predict",
        json=VALID_ORDER
    )

    assert response.status_code == 200

    data = response.json()

    assert data["predicted_order_value"] == pytest.approx(
        126.24681849064106,
        abs=1e-6
    )

    assert data["target"] == "order_value"
    assert data["feature_count"] == 14
    assert data["model_name"] == "RandomForestRegressor"


def test_categories_cannot_exceed_items():

    order = VALID_ORDER.copy()
    order["n_categories"] = 3

    response = client.post(
        "/predict",
        json=order
    )

    assert response.status_code == 422


def test_invalid_weekend_value():

    order = VALID_ORDER.copy()
    order["is_weekend"] = 0

    response = client.post(
        "/predict",
        json=order
    )

    assert response.status_code == 422


def test_invalid_same_state_value():

    order = VALID_ORDER.copy()
    order["same_state"] = 1

    response = client.post(
        "/predict",
        json=order
    )

    assert response.status_code == 422


def test_missing_feature():

    order = VALID_ORDER.copy()
    order.pop("weight_g")

    response = client.post(
        "/predict",
        json=order
    )

    assert response.status_code == 422


def test_extra_feature_rejected():

    order = VALID_ORDER.copy()
    order["order_value"] = 500

    response = client.post(
        "/predict",
        json=order
    )

    assert response.status_code == 422
