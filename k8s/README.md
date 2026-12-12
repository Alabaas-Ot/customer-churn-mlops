# Kubernetes Deployment and GitOps

This guide describes deploying the Customer Churn API on Minikube.

## Prerequisites
- Docker Desktop
- Minikube
- kubectl
- Docker image: customer-churn-mlops:local

## Start the Cluster
Start Minikube and check its status:

    minikube start --driver=docker
    kubectl get nodes
    minikube status

## Deploy

    minikube image load customer-churn-mlops:local
    kubectl apply -f k8s/
    kubectl rollout status deployment/churn-api --timeout=120s

## Verify

    kubectl get deployment churn-api
    kubectl get svc churn-api-service
    kubectl get pods -l app=churn-api

## Access the API

    kubectl port-forward svc/churn-api-service 8080:80

In another terminal:

    curl http://localhost:8080/health

## Self-Healing
Delete a pod to verify that Kubernetes replaces it:

    kubectl get pods -l app=churn-api
    kubectl delete pod POD_NAME
    kubectl get pods -l app=churn-api

## GitOps
The GitHub Actions GitOps workflow validates and applies changes under k8s/ on main. It uses a self-hosted runner connected to Minikube. Docker Desktop, Minikube, and the runner must be running for synchronization.

Manual synchronization:

    git pull
    kubectl apply -f k8s/
    kubectl rollout status deployment/churn-api --timeout=120s


## Rollback

If a deployment update causes problems, roll back to the previous ReplicaSet:

```bash
kubectl rollout history deployment/churn-api
kubectl rollout undo deployment/churn-api
kubectl rollout status deployment/churn-api --timeout=120s
kubectl get pods -l app=churn-api
```

The rollout status command confirms whether the previous version has been restored successfully.
