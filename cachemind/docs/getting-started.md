# Getting Started with CacheMind

Get CacheMind running in under 5 minutes.

## Installation

```bash
pip install cachemind
```

## Quick Start

### Option 1: Docker (Recommended)

```bash
git clone https://github.com/yourname/cachemind.git
cd cachemind/demo
docker compose up -d
```

Verify:
```bash
curl http://localhost:8000/health
# {"status":"ok","version":"2.0.0"}
```

### Option 2: Local Development

```bash
# Start Redis
docker run -d -p 6379:6379 redis:7-alpine

# Install dependencies
cd cachemind
pip install -r requirements.txt

# Start server
uvicorn app.main:app --reload --port 8000
```

## First Request

```bash
curl -X POST http://localhost:8000/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d '{
    "model": "gpt-4",
    "messages": [{"role": "user", "content": "What is RAG?"}]
  }'
```

## Python SDK

```python
from sdk.cachemind_client import CacheMind

client = CacheMind(api_key="cm_your_key")

# Chat
response = await client.chat([
    {"role": "user", "content": "What is RAG?"}
])

# Stats
stats = await client.stats()
print(f"Hit rate: {stats['hit_rate']}%")
```

## OpenAI SDK

```python
import openai

client = openai.OpenAI(
    base_url="http://localhost:8000/v1",
    api_key="cm_your_key"
)

response = client.chat.completions.create(
    model="gpt-4",
    messages=[{"role": "user", "content": "What is RAG?"}]
)
```

## What's Next?

- [Configuration](configuration.md) — All settings
- [Chatbot Tutorial](tutorials/chatbot.md) — Build a cached chatbot
- [RAG Tutorial](tutorials/rag.md) — Cache RAG responses
- [Multi-Tenant Tutorial](tutorials/multi-tenant-saas.md) — Isolated namespaces
- [Cost Optimization](tutorials/cost-optimization.md) — Maximize savings
