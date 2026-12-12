# Customer Churn Prediction — MLOps Project

## 1. Project Overview

This project implements an end-to-end MLOps workflow for customer churn
prediction. It combines model training and promotion, a validated prediction
API, containerization, automated CI and security scanning, and Kubernetes
deployment.

The system predicts whether a customer is likely to churn and returns a
churn probability.

## 2. Architecture

The project follows this workflow:

1. Dataset preparation and model training.
2. MLflow experiment tracking and candidate evaluation.
3. Model promotion through a metric-based promotion gate.
4. FastAPI loads the approved champion model.
5. Docker packages the API and model artifact.
6. GitHub Actions runs linting, automated tests, image building, and
   vulnerability scanning.
7. Kubernetes runs two API replicas behind a ClusterIP Service.

See the detailed <a href="docs/architecture.md">Architecture Diagram</a> and <a href="COST.md">Cost Analysis</a>.

## 3. Technology Stack

- Python and scikit-learn
- MLflow
- FastAPI and Pydantic
- Docker
- GitHub Actions
- Trivy vulnerability scanner
- Minikube and Kubernetes
- pytest and Ruff

## 4. Repository Structure

- `data/`: Churn training dataset.
- `src/api/`: FastAPI application and request validation.
- `src/train/`: Model training and MLflow tracking.
- `models/`: Champion and candidate model artifacts and metadata.
- `scripts/`: Model promotion utility.
- `tests/`: API and promotion-gate tests.
- `k8s/`: Kubernetes Deployment and Service manifests.
- `.github/workflows/`: CI and Kubernetes workflow definitions.
- `Dockerfile`: Container image definition.
- `requirements.txt`: Runtime dependencies.
- `requirements-dev.txt`: Development and test dependencies.

## 5. Run the API Locally

Use Python 3.11 and install the dependencies:

```bash
python -m pip install -r requirements-dev.txt

```
## 6. Run Tests

```bash
python -m ruff check src tests
python -m pytest -v
```

## 7. Run the API

```bash
uvicorn src.api.main:app --host 0.0.0.0 --port 8000
```

- Health check: http://localhost:8000/health
- API documentation: http://localhost:8000/docs
- Prediction endpoint: POST /predict

## 8. Docker

```bash
docker build -t customer-churn-mlops:local .
docker run --rm -p 8000:8000 customer-churn-mlops:local
```

## Quick Start with Docker Compose

Start the API with one command:

```bash
docker compose up --build
```

Open http://localhost:8000/health to verify the service, or http://localhost:8000/docs for API documentation.

Stop the service with `Ctrl+C`, then run `docker compose down`.

## 9. Kubernetes

See [Kubernetes Deployment Guide](k8s/README.md).

The application is deployed with two replicas behind a ClusterIP Service.

## 10. CI and GitOps

GitHub Actions runs linting, tests, Docker image building, Trivy security
scanning, and image publishing to GitHub Container Registry.

The GitOps workflow validates and applies Kubernetes manifest changes
from the main branch using a self-hosted runner connected to Minikube.

## 11. Model Training and Promotion

Candidate models are trained and evaluated using scikit-learn.
MLflow tracks experiments and metrics. The promotion gate checks candidate
metrics against configured thresholds before promoting a champion model.
