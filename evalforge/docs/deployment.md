# Deployment Guide

## Docker Compose

```bash
docker-compose up -d
```

Services:
- **evalforge**: API server (port 8000)
- **prometheus**: Metrics collection (port 9090)
- **grafana**: Dashboards (port 3000)

## Kubernetes

```bash
kubectl apply -f kubernetes/deployment.yaml
```

Includes:
- Deployment (2 replicas)
- Service (ClusterIP)
- Ingress
- ConfigMap
- Secret
- HPA (2-10 pods)
- PDB (min 1 available)

## Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| SECRET_KEY | change-me | JWT secret |
| OPENAI_API_KEY | | OpenAI API key |
| LLM_PROVIDER | mock | Default LLM provider |
| RESULTS_DIR | results | Results output directory |

## Production Checklist

- [ ] Set SECRET_KEY to strong random value
- [ ] Configure OPENAI_API_KEY
- [ ] Enable PostgreSQL for experiment storage
- [ ] Enable Redis for caching
- [ ] Set up Prometheus + Grafana
- [ ] Configure TLS for Ingress
- [ ] Set resource limits
