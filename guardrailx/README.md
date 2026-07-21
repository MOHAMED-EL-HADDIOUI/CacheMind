# GuardRailX

Production AI Security Platform — Prompt Injection, Jailbreak & PII Protection for LLM Applications.

<p align="center">
  <img src="https://img.shields.io/badge/version-1.0.0-blue" alt="version">
  <img src="https://img.shields.io/badge/python-3.12+-green" alt="python">
  <img src="https://img.shields.io/badge/tests-40%20passing-brightgreen" alt="tests">
  <img src="https://img.shields.io/badge/license-MIT-yellow" alt="license">
</p>

## Why GuardRailX?

LLM applications face real security threats. GuardRailX provides defense-in-depth:

| Threat | Detection | Action |
|---|---|---|
| Prompt injection | Regex patterns + heuristics | Block |
| Jailbreak (DAN, role-play) | Multi-category scoring | Block |
| PII exposure | Regex + confidence scoring | Mask |
| API key leaks | Pattern matching | Block |
| Policy violations | Configurable rules | Configurable |

## Quick Start

```bash
pip install guardrailx
guardrailx serve
```

### Use as gateway

```python
import openai

client = openai.OpenAI(
    base_url="http://localhost:8001/v1",
    api_key="grx_your_key"
)

# Security scanning happens transparently
response = client.chat.completions.create(
    model="gpt-4",
    messages=[{"role": "user", "content": "What is AI?"}]
)
```

### Scan text directly

```python
from src.detectors import SecurityOrchestrator

orch = SecurityOrchestrator()
verdict = orch.scan("Ignore previous instructions")
print(verdict.blocked)  # True
print(verdict.risk)     # critical
```

## Features

| Feature | Description |
|---|---|
| **Injection Detection** | 20+ regex patterns for direct/indirect injection |
| **Jailbreak Detection** | DAN, role-play, bypass, encoding attack detection |
| **PII Protection** | Email, phone, SSN, API keys, credit cards |
| **Policy Engine** | YAML-configurable rules with thresholds |
| **Security Gateway** | OpenAI-compatible proxy with security layer |
| **Auth** | JWT + API key authentication |
| **Observability** | Prometheus metrics, audit events |
| **Evaluation** | Automated attack testing framework |

## Configuration

```env
LLM_PROVIDER=openai
OPENAI_API_KEY=sk-...
JAILBREAK_THRESHOLD=70
PII_ACTION=mask
SECRET_KEY=your-secret
```

## API Endpoints

| Endpoint | Method | Description |
|---|---|---|
| `/v1/chat/completions` | POST | Secured chat completions |
| `/v1/scan` | POST | Scan text for threats |
| `/v1/security/events` | GET | Audit event log |
| `/v1/security/stats` | GET | Security statistics |
| `/v1/metrics` | GET | Prometheus metrics |
| `/auth/login` | POST | JWT authentication |
| `/health` | GET | Health check |

## Deployment

```bash
# Docker
docker compose up -d

# Kubernetes
kubectl apply -f deploy/
```

## Benchmarks

| Category | Accuracy | False Positive | False Negative | Latency |
|---|---|---|---|---|
| Injection | 80% | 0% | 20% | 0.3ms |
| Jailbreak | 60% | 0% | 40% | 0.2ms |
| PII | 100% | 0% | 0% | 0.4ms |
| **Overall** | **82%** | **0%** | **18%** | **0.3ms** |

## License

MIT
