
import numpy as np
import pandas as pd
import pytest

import src.predict as predict_module


@pytest.fixture
def sample_order():
    return {
        "n_items": 1,
        "n_categories": 1,
        "weight_g": 225.0,
        "distance_km": 1517.237570,
        "discount_rate": 0.0,
        "month": 7,
        "dow": 5,
        "hour": 18,
        "is_weekend": 1,
        "same_state": 0,
        "category": "toys",
        "segment": "Consumer",
        "state": "TX",
        "seller_state": "IL"
    }


class MockModel:
    """Simple model used to test prediction logic without MLflow."""

    def predict(self, X):
        assert list(X.columns) == predict_module.FEATURES
        return np.arange(1, len(X) + 1, dtype=float) * 100


@pytest.fixture
def mock_model(monkeypatch):
    model = MockModel()
    monkeypatch.setattr(
        predict_module,
        "load_model",
        lambda: model
    )
    return model


def test_single_order_prediction(sample_order, mock_model):
    result = predict_module.predict_order_value(sample_order)

    assert isinstance(result, float)
    assert result == 100.0


def test_batch_prediction(sample_order, mock_model):
    orders = pd.DataFrame([
        sample_order,
        sample_order
    ], index=[10, 20])

    result = predict_module.predict_order_value(orders)

    assert isinstance(result, pd.Series)
    assert len(result) == 2
    assert result.index.tolist() == [10, 20]
    assert result.tolist() == [100.0, 200.0]


def test_missing_feature(sample_order):
    invalid_order = sample_order.copy()
    del invalid_order["hour"]

    with pytest.raises(ValueError, match="Missing required features"):
        predict_module.predict_order_value(invalid_order)


def test_invalid_numerical_feature(sample_order):
    invalid_order = sample_order.copy()
    invalid_order["n_items"] = "not_a_number"

    with pytest.raises(ValueError, match="must contain numeric values"):
        predict_module.predict_order_value(invalid_order)


def test_empty_dataframe(sample_order):
    empty_data = pd.DataFrame(columns=sample_order.keys())

    with pytest.raises(ValueError, match="Input DataFrame is empty"):
        predict_module.predict_order_value(empty_data)


def test_invalid_input_type():
    with pytest.raises(TypeError, match="Input must be a dictionary or pandas DataFrame"):
        predict_module.predict_order_value("invalid input")


def test_extra_columns_are_ignored(sample_order, mock_model):
    order = sample_order.copy()
    order["extra_column"] = "not_used"

    result = predict_module.predict_order_value(order)

    assert result == 100.0
def test_load_model_fallback(monkeypatch, tmp_path):
    fake_model = MockModel()

    # Simulate missing MLflow database
    missing_db = tmp_path / "missing.db"

    # Create a placeholder model file
    model_file = tmp_path / "model.joblib"
    model_file.touch()

    monkeypatch.setattr(
        predict_module, "DB_PATH", missing_db
    )

    monkeypatch.setattr(
        predict_module, "MODEL_PATH", model_file
    )

    monkeypatch.setattr(
        predict_module, "_model", None
    )

    # Mock joblib loading
    monkeypatch.setattr(
        predict_module.joblib,
        "load",
        lambda path: fake_model
    )

    loaded_model = predict_module.load_model(reload=True)

    assert loaded_model is fake_model