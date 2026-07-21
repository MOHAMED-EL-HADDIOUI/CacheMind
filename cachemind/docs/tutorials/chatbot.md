# Tutorial: Build a Cached Chatbot

Build a FastAPI chatbot that uses CacheMind for semantic caching.

## Step 1: Install Dependencies

```bash
pip install cachemind fastapi uvicorn openai
```

## Step 2: Start CacheMind

```bash
# Option A: Docker
docker run -d -p 6379:6379 redis:7-alpine
uvicorn app.main:app --port 8000

# Option B: Docker Compose (from demo/)
cd demo && docker compose up -d
```

## Step 3: Create the Chatbot

```python
# chatbot.py
from fastapi import FastAPI
from pydantic import BaseModel
import openai

app = FastAPI(title="Cached Chatbot")

# Point OpenAI at CacheMind
client = openai.OpenAI(
    base_url="http://localhost:8000/v1",
    api_key="cm_your_key"
)

class ChatRequest(BaseModel):
    message: str

@app.post("/chat")
async def chat(req: ChatRequest):
    response = client.chat.completions.create(
        model="gpt-4",
        messages=[
            {"role": "system", "content": "You are a helpful assistant."},
            {"role": "user", "content": req.message},
        ],
    )
    return {
        "response": response.choices[0].message.content,
        "model": "gpt-4",
    }

@app.get("/health")
async def health():
    import httpx
    stats = httpx.get("http://localhost:8000/v1/cache/stats").json()
    return {"status": "ok", "cache_hit_rate": stats.get("hit_rate", 0)}
```

## Step 4: Run

```bash
uvicorn chatbot:app --port 3000
```

## Step 5: Test

```bash
# First request (cache miss)
curl -X POST http://localhost:3000/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "What is Python?"}'

# Similar request (cache hit)
curl -X POST http://localhost:3000/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "Tell me about Python"}'

# Check stats
curl http://localhost:3000/health
```

## How It Works

1. User sends message to chatbot
2. Chatbot forwards to CacheMind (OpenAI-compatible)
3. CacheMind checks for similar cached responses
4. If found → returns cached response (~5ms)
5. If not → calls LLM, caches response, returns it

## Next Steps

- [RAG Tutorial](rag.md) — Cache RAG responses
- [Multi-Tenant Tutorial](multi-tenant-saas.md) — Isolated namespaces
- [Configuration](../configuration.md) — All settings
