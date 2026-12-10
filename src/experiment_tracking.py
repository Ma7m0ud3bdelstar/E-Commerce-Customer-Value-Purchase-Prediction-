
from pathlib import Path
import json
import mlflow
import mlflow.sklearn

PROJECT_ROOT = Path(__file__).resolve().parent.parent
MODELS_DIR = PROJECT_ROOT / "models"

MLFLOW_DB_PATH = PROJECT_ROOT / "mlflow.db"

mlflow.set_tracking_uri(
    f"sqlite:///{MLFLOW_DB_PATH.as_posix()}"
)

REGRESSION_EXPERIMENT = "order-value-regression"
CLASSIFICATION_EXPERIMENT = "high-value-order-classification"


def set_experiment(experiment_name: str):
    return mlflow.set_experiment(experiment_name)


def log_order_value_regression():
    model_path = MODELS_DIR / "order_value_regressor.joblib"
    metadata_path = MODELS_DIR / "order_value_regression_metadata.json"

    with open(metadata_path, "r", encoding="utf-8") as file:
        metadata = json.load(file)

    experiment = set_experiment(REGRESSION_EXPERIMENT)

    with mlflow.start_run(
        experiment_id=experiment.experiment_id,
        run_name="RandomForestRegressor"
    ):
        mlflow.log_param("model_name", metadata["model_name"])
        mlflow.log_param("target", metadata["target"])
        mlflow.log_param("n_features", metadata["n_features"])

        mlflow.log_params(metadata["model_parameters"])
        mlflow.log_param("target_transformation", "log1p")

        mlflow.log_dict(metadata, "metadata/model_metadata.json")

        # model = mlflow.sklearn.load_model if False else None

        mlflow.log_artifact(str(model_path), artifact_path="model")
        mlflow.log_artifact(str(metadata_path), artifact_path="metadata")

    return "Order-Value Regression logged successfully."


def log_high_value_order_classification():
    model_path = MODELS_DIR / "high_value_order_classifier.joblib"
    metadata_path = MODELS_DIR / "high_value_order_metadata.json"

    with open(metadata_path, "r", encoding="utf-8") as file:
        metadata = json.load(file)

    experiment = set_experiment(CLASSIFICATION_EXPERIMENT)

    with mlflow.start_run(
        experiment_id=experiment.experiment_id,
        run_name=metadata["model_name"]
    ):
        mlflow.log_param("model_name", metadata["model_name"])
        mlflow.log_param("target", metadata["target"])
        mlflow.log_param("n_features", metadata["n_features"])
        mlflow.log_param("threshold", metadata["threshold"])
        mlflow.log_param("evaluation_period", metadata["evaluation_period"])

        mlflow.log_param(
            "high_value_threshold",
            metadata["high_value_definition"]["value"]
        )

        mlflow.log_metrics(metadata["test_metrics"])

        mlflow.log_dict(
            metadata,
            "metadata/model_metadata.json"
        )

        mlflow.log_artifact(str(model_path), artifact_path="model")
        mlflow.log_artifact(str(metadata_path), artifact_path="metadata")

    return "High-Value Order Classification logged successfully."
