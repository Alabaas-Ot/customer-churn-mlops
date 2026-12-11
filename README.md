# Customer Churn Prediction - MLOps Project

## Project Overview
An end-to-end MLOps system for predicting customer churn.

## Team
- Member 1:
- Member 2:
- Member 3:
- Member 4:

## Technology Stack
- Python
- FastAPI
- Docker
- GitHub Actions
- MLflow
- Minikube
- Kubernetes

## Project Structure
- data/: Dataset
- src/: Application and training code
- tests/: Automated tests
- scripts/: Utility scripts
- k8s/: Kubernetes manifests
- docs/: Architecture and documentation

## Run the API

From the repository root, use Python 3.12 and run:

```sh
python -m pip install -r requirements-dev.txt
python -m uvicorn src.api.main:app --host 0.0.0.0 --port 8000
```

Open http://127.0.0.1:8000/docs to try both endpoints. The service loads
`models/champion.joblib` once at startup. Set `MODEL_PATH` before launch to
serve another compatible trusted artifact. The dependencies pin scikit-learn
to the version used to serialize the current champion.

- `GET /health` returns `{"status":"ok"}` when the model is ready.
- `POST /predict` accepts one customer. Send a JSON body such as:

```json
{
  "tenure_months": 1,
  "monthly_fee": 91.49,
  "support_calls": 4,
  "contract": "month-to-month",
  "internet_service": "fiber"
}
```

The response includes `churn_prediction` (0 or 1) and `churn_probability`
(the probability of class 1). Numeric fields must be nonnegative, and
`tenure_months` and `support_calls` must be integers. Accepted contracts are
`month-to-month`, `one-year`, and `two-year`. Internet service must be
`fiber`, `dsl`, or `none`.

Invalid requests return HTTP 422, an unavailable champion returns HTTP 503,
and prediction failures return HTTP 500.

## Running Tests

```sh
python -m pytest -q
```

The API tests use the checked-in champion and compare the API response against
its direct prediction. They also cover validation and failure responses.
