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
