# E-commerce Intelligence

An end-to-end machine learning project focused on e-commerce data analysis and predictive modeling.

## Current ML Task: Order-Value Regression

The current task predicts the monetary value of an e-commerce order using a Random Forest Regression pipeline.

### Model Information

| Property | Value |
|---|---|
| Algorithm | RandomForestRegressor |
| Target | order_value |
| Number of Features | 14 |
| Numerical Features | 10 |
| Categorical Features | 4 |
| Target Transformation | log1p |
| Inverse Transformation | expm1 |

### Model Evaluation

Evaluated on 50,000 held-out test samples.

| Metric | Result |
|---|---:|
| MAE | 369.6506 |
| RMSE | 545.1150 |
| R² | 0.7017 |

## MLflow Tracking & Model Registry

MLflow is used for experiment tracking, model logging, versioning, evaluation tracking, and model management.

| Property | Value |
|---|---|
| Experiment | order-value-regression |
| Registered Model | order-value-regressor |
| Current Version | 1 |
| Model Alias | champion |
| Model Status | READY |
| Tracking Database | mlflow.db |

### Registered Model Features

**Numerical Features**
- n_items
- n_categories
- weight_g
- distance_km
- discount_rate
- month
- dow
- hour
- is_weekend
- same_state

**Categorical Features**
- category
- segment
- state
- seller_state

## Prediction Module

The prediction module is located at:

`src/predict.py`

It supports:
- Loading the champion model from MLflow Registry.
- Falling back to the bundled Joblib model when MLflow is unavailable.
- Single-order predictions.
- Batch predictions using pandas DataFrames.
- Input validation.
- Returning predictions in the original order-value scale.

### Environment Setup

Activate the project environment using PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
```

### Load the Registered Model

```powershell
python -c "from src.predict import load_model; print(type(load_model()).__name__)"
```

### Single-Order Prediction

```python
from src.predict import predict_order_value

sample_order = {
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

prediction = predict_order_value(sample_order)

print("Predicted Order Value:", prediction)
```

### Batch Prediction

```python
import pandas as pd
from src.predict import predict_order_value

orders = pd.DataFrame([
    {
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
])

predictions = predict_order_value(orders)

print(predictions)
```

## Project Structure

```text
D:\project
│
├── src/
│   └── predict.py
│
├── models/
│   └── order_value_regression_metadata.json
│
├── data/
├── notebooks/
├── .venv/
├── mlflow.db
└── README.md
```

## Testing

The prediction module has been tested for:

- Successful MLflow model loading.
- Single-order prediction.
- Batch prediction.
- Missing feature detection.
- Invalid numerical input detection.
- Empty DataFrame detection.

All tested cases passed successfully.

## Automated Testing

The project uses pytest for automated testing.

Run all tests from PowerShell:

.\.venv\Scripts\python.exe -m pytest tests -v

### Test Coverage

- Single-order prediction.
- Batch prediction.
- Missing required features.
- Invalid numerical values.
- Empty DataFrames.
- Invalid input types.
- Extra columns handling.

All 8 unit tests passed.

Note: Unit tests use a mock model. Actual MLflow model loading and prediction were tested separately.
