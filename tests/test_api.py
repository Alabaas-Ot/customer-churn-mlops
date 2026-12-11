from unittest.mock import patch

import joblib
import pandas as pd
import pytest
from fastapi.testclient import TestClient

from src.api.main import DEFAULT_MODEL_PATH, create_app

CUSTOMER = {
    "tenure_months": 1,
    "monthly_fee": 91.49,
    "support_calls": 4,
    "contract": "month-to-month",
    "internet_service": "fiber",
}


@pytest.fixture
def client(monkeypatch):
    monkeypatch.delenv("MODEL_PATH", raising=False)
    with TestClient(create_app()) as test_client:
        yield test_client


def test_health(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_prediction_matches_champion_pipeline(client):
    champion = joblib.load(DEFAULT_MODEL_PATH)
    row = pd.DataFrame([CUSTOMER], columns=champion.feature_names_in_)
    response = client.post("/predict", json=CUSTOMER)
    assert response.status_code == 200
    assert response.json()["churn_prediction"] == champion.predict(row)[0]
    positive_index = champion.classes_.tolist().index(1)
    assert response.json()["churn_probability"] == pytest.approx(
        champion.predict_proba(row)[0, positive_index]
    )


@pytest.mark.parametrize(
    "payload,field",
    [
        ({k: v for k, v in CUSTOMER.items() if k != "tenure_months"}, "tenure_months"),
        ({**CUSTOMER, "customer_id": "C110000"}, "customer_id"),
        ({**CUSTOMER, "monthly_fee": -1}, "monthly_fee"),
        ({**CUSTOMER, "support_calls": 1.5}, "support_calls"),
        ({**CUSTOMER, "tenure_months": "1"}, "tenure_months"),
        ({**CUSTOMER, "contract": "invalid"}, "contract"),
    ],
)
def test_invalid_fields(client, payload, field):
    response = client.post("/predict", json=payload)
    assert response.status_code == 422
    assert ["body", field] in [error["loc"] for error in response.json()["detail"]]


def test_non_finite_fee(client):
    response = client.post(
        "/predict",
        content=(
            '{"monthly_fee":1e400,"support_calls":4,"tenure_months":1,'
            '"internet_service":"fiber","contract":"month-to-month"}'
        ),
        headers={"Content-Type": "application/json"},
    )
    assert response.status_code == 422


@pytest.mark.parametrize("route", ["/health", "/predict"])
def test_missing_champion_returns_503(tmp_path, route):
    with TestClient(create_app(tmp_path / "missing.joblib")) as client:
        if route == "/health":
            response = client.get(route)
        else:
            response = client.post(route, json=CUSTOMER)
    assert response.status_code == 503
    assert response.json() == {"detail": "Model unavailable"}


def test_prediction_error_returns_500(client):
    with patch.object(client.app.state.model, "predict", side_effect=RuntimeError):
        response = client.post("/predict", json=CUSTOMER)
    assert response.status_code == 500
    assert response.json() == {"detail": "Prediction failed"}
