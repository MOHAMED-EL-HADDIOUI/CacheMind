# Deployment Guide

## Docker Compose (Development)

```bash
cd cachemind
docker compose up -d
```

Services: API (8000), Redis (6379), Qdrant (6333), Prometheus (9090), Grafana (3000)

## Kubernetes (Production)

### Prerequisites
- Kubernetes cluster (1.25+)
- kubectl configured
- nginx ingress controller

### Deploy

```bash
kubectl apply -f deploy/namespace.yaml
kubectl apply -f deploy/configmap.yaml
kubectl apply -f deploy/secrets.yaml
kubectl apply -f deploy/deployment.yaml
kubectl apply -f deploy/service.yaml
kubectl apply -f deploy/ingress.yaml
kubectl apply -f deploy/hpa.yaml
```

### Verify

```bash
kubectl -n cachemind get pods
kubectl -n cachemind logs -l app=cachemind-api
curl https://cachemind.example.com/health
```

### Scaling

```bash
kubectl -n cachemind scale deployment cachemind-api --replicas=5
```

### Rolling Update

```bash
kubectl -n cachemind set image deployment/cachemind-api cachemind=cachemind:2.1.0
```

## Helm

```bash
helm install cachemind ./helm/cachemind
helm upgrade cachemind ./helm/cachemind --set config.cacheSimilarityThreshold=0.80
```

## Environment Variables

See `.env.example` for all configuration options.
