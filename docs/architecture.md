# System Architecture

The diagram below illustrates the project workflow from model training to deployment.

```mermaid
flowchart TD
    A[Churn Dataset] --> B[Model Training]
    B --> C[MLflow Tracking]
    C --> D[Model Promotion Gate]
    D --> E[Champion Model]
    E --> F[Docker Image]
    F --> G[FastAPI Service]
    G --> H[Kubernetes Deployment]
    H --> I[Two API Replicas]
    I --> J[ClusterIP Service]
    J --> K[Health and Prediction Requests]

    L[GitHub Pull Request] --> M[GitHub Actions CI]
    M --> N[Ruff and Pytest]
    M --> O[Docker Build and Trivy Scan]
    O --> P[GitHub Container Registry]

    Q[Kubernetes Manifest Changes] --> R[GitOps Workflow]
    R --> S[Self-hosted Runner]
    S --> H
```
