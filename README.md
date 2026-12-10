# E-Commerce Intelligence: Order-Value Prediction & Business Analytics

An end-to-end machine-learning project that turns e-commerce order data into business insights and order-value predictions. The project includes a DuckDB-backed analytics layer, a Random Forest regression pipeline tracked with MLflow, an interactive Streamlit dashboard, a FastAPI prediction service, Docker-based local deployment, and automated tests with GitHub Actions.

<p align="left">
  <a href="https://325579mgzuszwpjssgffeq.streamlit.app/"><strong>▶ Live Dashboard Demo</strong></a>
  ·
  <a href="https://github.com/Ma7m0ud3bdelstar/E-Commerce-Customer-Value-Purchase-Prediction-/actions"><strong>GitHub Actions</strong></a>
</p>

![Python](https://img.shields.io/badge/Python-3.13-blue)
![Streamlit](https://img.shields.io/badge/Streamlit-Dashboard-FF4B4B)
![FastAPI](https://img.shields.io/badge/FastAPI-API-009688)
![MLflow](https://img.shields.io/badge/MLflow-Experiment%20Tracking-0194E2)
![Docker](https://img.shields.io/badge/Docker-Compose-2496ED)
![Tests](https://img.shields.io/badge/Automated%20Tests-17%20passing-brightgreen)

> **Current deployment status:** The Streamlit dashboard is publicly available. The FastAPI service has been tested locally and inside Docker, but it does not yet have a separate public API deployment. The dashboard currently calls the prediction module directly; it is not yet configured to call a remote FastAPI URL.

---

## 1. Project Overview

E-commerce teams need to understand order performance and estimate the value of incoming orders. This project provides two connected capabilities:

- **Business analytics:** explore order volume and order value over time, compare product categories, and inspect geographic performance by state.
- **Order-value prediction:** submit order characteristics and receive an estimated `order_value` from a trained regression model.

The current machine-learning task is **order-value regression**. It is distinct from a purchase/no-purchase classification task.

## 2. Live Demo

### Streamlit Dashboard

[Open the E-Commerce Intelligence Dashboard](https://325579mgzuszwpjssgffeq.streamlit.app/)

The dashboard contains five sections:

| Section | What it shows |
|---|---|
| Overview | Order KPIs, monthly order volume, and recent orders |
| Sales Analytics | Monthly revenue, average order value over time, and monthly data |
| Category Analysis | Order volume and order-value distribution by product category |
| Geographic Analysis | Order value and order volume compared across states |
| Order Value Prediction | A form for entering order characteristics and obtaining a model prediction |

### Dashboard KPI snapshot

The currently published dashboard reports the following summary values:

| KPI | Value |
|---|---:|
| Orders in dashboard summary | 933,748 |
| Total order value | 1,133,623,855.90 |
| Average order value | 1,214.06 |
| Median order value | 913.07 |

These figures describe the dashboard's current data view; they are not model evaluation metrics.

## 3. Machine-Learning Model

The current model is a `RandomForestRegressor` trained to predict `order_value`.

### Model configuration

| Property | Value |
|---|---|
| Algorithm | `RandomForestRegressor` (Tuned) |
| Prediction target | `order_value` |
| Input features | 14 |
| Numerical features | 10 |
| Categorical features | 4 |
| Target transformation | `log1p` |
| Prediction inverse transformation | `expm1` |
| Evaluation set | 50,000 held-out test samples |

### Selected hyperparameters

| Parameter | Value |
|---|---:|
| `n_estimators` | 100 |
| `max_depth` | 12 |
| `min_samples_leaf` | 20 |
| `min_samples_split` | 2 |
| `max_features` | 1.0 |
| `random_state` | 42 |

### Held-out test performance

| Metric | Result |
|---|---:|
| MAE | 369.7204 |
| RMSE | 544.1572 |
| R² | 0.7027 |

The selected tuned Random Forest model achieved an MAE of 369.7204, an RMSE of 544.1572, and an R² of 0.7027 on 50,000 held-out test samples.


### Model features

**Numerical features (10)**

- `n_items`
- `n_categories`
- `weight_g`
- `distance_km`
- `discount_rate`
- `month`
- `dow`
- `hour`
- `is_weekend`
- `same_state`

**Categorical features (4)**

- `category`
- `segment`
- `state`
- `seller_state`

### MLflow tracking and registry

MLflow is used for experiment tracking, model logging, versioning, evaluation tracking, and model management.

| Property | Value |
|---|---|
| Experiment | `order-value-regression` |
| Registered model | `order-value-regressor` |
| Recorded model version | `1` |
| Alias | `champion` |
| Recorded status | `READY` |

The prediction module attempts to load the `champion` alias from the MLflow Model Registry. If the local MLflow registry is unavailable, it falls back to the bundled Joblib model at `models/order_value_regressor.joblib`.

## 4. Application Architecture

```mermaid
flowchart TD
    A[Prepared order data] --> B[DuckDB analytics layer]
    B --> C[Parquet serving dataset]
    C --> D[Streamlit dashboard]
    E[Trained Random Forest pipeline] --> F[MLflow tracking and registry]
    E --> G[Joblib model artifact]
    F --> H[src/predict.py]
    G --> H
    H --> I[FastAPI prediction API]
    H --> D
    J[GitHub repository] --> K[GitHub Actions CI]
    J --> L[Docker build]
    L --> M[Docker Compose]
    M --> D
    M --> I
```

The Streamlit dashboard and FastAPI service use the same prediction module, `src/predict.py`, and the same 14-feature model contract. In the current dashboard implementation, predictions are produced directly through this module rather than by making an HTTP request to FastAPI.

## 5. Technology Stack

- **Python 3.13** — application and machine-learning code
- **DuckDB** — analytical queries and serving-data preparation
- **Pandas / NumPy** — data handling and numerical processing
- **Scikit-learn** — Random Forest regression pipeline
- **MLflow** — experiment tracking and model registry
- **Joblib** — bundled model fallback
- **Streamlit** — interactive analytics and prediction dashboard
- **Plotly** — interactive charts
- **FastAPI / Pydantic** — prediction API and request validation
- **Docker / Docker Compose** — reproducible local services
- **pytest / GitHub Actions** — automated testing and CI

## 6. Repository Structure

```text
.
├── app/
│   ├── data/
│   │   └── order_features.parquet
│   ├── database.py
│   ├── main.py
│   └── streamlit_app.py
├── models/
│   ├── order_value_regressor.joblib
│   └── order_value_regression_metadata.json
├── src/
│   ├── predict.py
│   └── build_serving.py
├── tests/
│   ├── test_api.py
│   └── test_predict.py
├── .github/
│   └── workflows/
│       └── ci.yml
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
├── requirements-ci.txt
└── README.md
```

Other project folders and research assets may also exist in the repository; the tree above highlights the main application and deployment files.

## 7. Run Locally

### Prerequisites

- Python 3.13
- Git
- Optional: Docker Desktop with the WSL 2 backend

### Clone and install

```powershell
git clone https://github.com/Ma7m0ud3bdelstar/E-Commerce-Customer-Value-Purchase-Prediction-.git
cd E-Commerce-Customer-Value-Purchase-Prediction-

python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

### Run the Streamlit dashboard

```powershell
python -m streamlit run app/streamlit_app.py
```

Open `http://localhost:8501`.

### Run the FastAPI service

In a separate terminal, with the project environment activated:

```powershell
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

- Health check: `http://127.0.0.1:8000/health`
- Model information: `http://127.0.0.1:8000/model-info`
- Interactive API documentation: `http://127.0.0.1:8000/docs`

### Run both services with Docker Compose

Make sure Docker Desktop is running, then execute:

```powershell
docker compose up --build -d
docker compose ps
docker compose logs --tail 50
```

Local service URLs:

- Streamlit: `http://localhost:8501`
- FastAPI: `http://localhost:8000/docs`

Stop the services with:

```powershell
docker compose down
```

## 8. FastAPI Endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| `GET` | `/` | Service information |
| `GET` | `/health` | Health check |
| `GET` | `/model-info` | Model name, target, and feature list |
| `POST` | `/predict` | Validate an order and return its predicted value |

### Example prediction request

```json
{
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
  "seller_state": "IL"
}
```

### Example prediction response

```json
{
  "predicted_order_value": 126.24681849064106,
  "target": "order_value",
  "model_name": "RandomForestRegressor",
  "feature_count": 14
}
```

The request schema rejects missing or unexpected fields and validates feature relationships, including `n_categories <= n_items`, the weekend flag, and whether the customer and seller states match.

## 9. Testing and Continuous Integration

Run the full automated test suite locally:

```powershell
python -m pip install -r requirements-ci.txt
python -m pip check
python -m pytest tests -v
```

**Latest verified local result:** 17 tests passed — 9 API tests and 8 prediction-module tests.

GitHub Actions runs the same checks on pushes and pull requests targeting `main`:

1. Check out the repository.
2. Set up Python 3.13.
3. Install `requirements-ci.txt`.
4. Run `pip check`.
5. Run `pytest tests -v`.

[View GitHub Actions runs](https://github.com/Ma7m0ud3bdelstar/E-Commerce-Customer-Value-Purchase-Prediction-/actions)

## 10. Current Deployment Status and Next Steps

| Component | Status |
|---|---|
| Streamlit Community Cloud dashboard | Public demo available |
| FastAPI prediction service | Tested locally and in Docker; public deployment not yet completed |
| Docker Compose | Both services tested locally |
| GitHub Actions CI | Workflow configured; 17 tests passed in the verified run |
| Dashboard-to-remote-API integration | Not implemented yet; dashboard currently calls `src/predict.py` directly |

Potential next steps:

- Publish the FastAPI service on a suitable hosting platform.
- Connect the dashboard's prediction form to the public API when deployed.
- Add request authentication, rate limiting, and production monitoring before exposing the API for unrestricted use.
- Add dashboard screenshots and model-analysis visualizations to the repository.

---

## Author

**Mahmoud Alaa**

[GitHub Repository](https://github.com/Ma7m0ud3bdelstar/E-Commerce-Customer-Value-Purchase-Prediction-) · [Live Dashboard](https://325579mgzuszwpjssgffeq.streamlit.app/)
