# CacheMind SDK

Lightweight Python client for CacheMind LLM Gateway.

## Installation

```bash
pip install cachemind
```

## Quick Start

```python
from cachemind import CacheMind

client = CacheMind(base_url="http://localhost:8000", api_key="cm_your_key")

# Async
response = await client.chat([{"role": "user", "content": "What is RAG?"}])

# Sync
response = client.chat_sync([{"role": "user", "content": "What is RAG?"}])

# Stats
stats = await client.stats()
print(f"Hit rate: {stats['hit_rate']}%")
```

## API

| Method | Description |
|---|---|
| `chat(messages, model, temperature, stream)` | Async chat completion |
| `chat_sync(messages, model, temperature)` | Sync chat completion |
| `stats()` | Cache statistics |
| `clear_cache(namespace?)` | Clear cache |
| `benchmark()` | Run benchmark |
| `analytics(model?)` | Cost analytics |
| `quality_report()` | Cache quality report |
| `health()` | Health check |
| `close()` | Close client |
