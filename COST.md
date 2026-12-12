# Cost Analysis

## Overview
This project uses local development tools and does not require paid cloud hosting for the demonstrated deployment.

## Cost Breakdown
| Component | Usage | Cost Consideration |
|---|---|---|
| Python and scikit-learn | Training and inference | Open-source; local compute required |
| MLflow | Experiment tracking | Locally hosted; no managed service |
| FastAPI | Prediction API | Open-source |
| Docker | Containerization | Docker Desktop licensing terms may apply |
| GitHub Actions | CI workflows | Subject to plan allowances; extra usage may cost money |
| GHCR | Image storage | Subject to storage and bandwidth allowances |
| Minikube and Kubernetes | Local deployment | No cloud cluster charge |
| Trivy | Security scanning | Open-source |

## Estimated Deployment Cost
The demonstrated deployment runs locally using Docker Desktop and Minikube. Direct cloud infrastructure cost: USD 0. This excludes electricity, internet, hardware, and applicable licensing or usage charges.

## Production Considerations
A public production deployment would require cloud compute, storage, monitoring, and networking. Costs depend on provider, region, resources, and traffic. GitHub Actions and GHCR usage should be monitored against account allowances.
