# Tutorial: Multi-Tenant SaaS

Isolate cache namespaces per tenant.

## Architecture

```
Tenant A ──┐
           ├──► CacheMind ──► Redis
Tenant B ──┘      │
                   ├── ns:tenant_a:*
                   └── ns:tenant_b:*
```

## Step 1: Create Tenant API Keys

```bash
# Login
TOKEN=$(curl -s -X POST http://localhost:8000/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username":"admin","password":"admin"}' | jq -r '.access_token')

# Create API key for Tenant A
curl -X POST http://localhost:8000/auth/api-keys \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"name":"tenant-a-key","scopes":["chat:completions"]}'
```

## Step 2: Use Tenant-Scoped Requests

```python
import openai

# Tenant A
tenant_a = openai.OpenAI(
    base_url="http://localhost:8000/v1",
    api_key="cm_tenant_a_key",
)

# Tenant B
tenant_b = openai.OpenAI(
    base_url="http://localhost:8000/v1",
    api_key="cm_tenant_b_key",
)

# Each tenant's cache is isolated
tenant_a.chat.completions.create(
    model="gpt-4",
    messages=[{"role": "user", "content": "What is our return policy?"}],
)

tenant_b.chat.completions.create(
    model="gpt-4",
    messages=[{"role": "user", "content": "What is our return policy?"}],
)
# Same question, different caches — no cross-tenant leakage
```

## Step 3: Monitor Per-Tenant

```bash
# Tenant A stats
curl "http://localhost:8000/v1/cache/stats?namespace=tenant_a"

# Tenant B stats
curl "http://localhost:8000/v1/cache/stats?namespace=tenant_b"
```

## Step 4: Clear Tenant Cache

```bash
# Clear only Tenant A's cache
curl -X POST "http://localhost:8000/v1/cache/clear?namespace=tenant_a"
```

## Best Practices

1. **One namespace per tenant**: Ensure complete isolation
2. **Separate API keys**: Each tenant gets their own key
3. **Monitor usage**: Track per-tenant costs and hit rates
4. **Set TTLs**: Different tenants may need different cache lifetimes

## Next Steps

- [Cost Optimization](cost-optimization.md) — Maximize savings
- [Configuration](../configuration.md) — All settings
