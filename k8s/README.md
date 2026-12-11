# Kubernetes & GitOps Deployment (`k8s/`)

This directory contains the Kubernetes manifests and operational steps for deploying the **Customer Churn** service on a local **minikube** cluster using a Git-driven (**GitOps**) workflow.

## Repository Manifests

* `k8s/deployment.yaml`: Defines the `churn-api` `Deployment` with:
  * `replicas: 2` for redundancy and self-healing.
  * Container port `8000`.
  * Resource `requests` (`250m` CPU, `256Mi` memory) and `limits` (`500m` CPU, `512Mi` memory).
  * `livenessProbe` and `readinessProbe` configured on `/health` (`port: 8000`).
* `k8s/service.yaml`: Defines `churn-api-service` (`ClusterIP`) exposing port `80` and targeting container port `8000`.

## Prerequisites & Cluster Setup (Windows + Docker)

1. Start Docker Desktop.
2. Start the minikube cluster using the Docker driver:
   ```powershell
   minikube start --driver=docker
   kubectl get nodes

 GitOps Workflow
In this setup, Git (main) acts as the source of truth for desired deployment state:

1. Update manifest files under k8s/ (such as image tag, replicas, probes, or resource settings) and commit/push to Git.

2. Pull the latest changes locally and apply them to the cluster:
       git pull
       kubectl apply -f k8s/
3. Verify the rollout and resource status:
      kubectl get deployment churn-api
      kubectl get svc churn-api-service
      kubectl get pods -l app=churn-api

Pod Failure & Self-Healing Test
1. To verify that Kubernetes automatically replaces a terminated or unhealthy Pod to maintain replicas: 2:
    kubectl get pods -l app=churn-api
    kubectl delete pod <pod-name>
    kubectl get pods -l app=churn-api
   The ReplicaSet controller immediately schedules a replacement Pod so the desired replica count is preserved.
  
