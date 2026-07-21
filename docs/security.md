# Security

## Authentication

CacheMind supports two auth methods:

### JWT Tokens
```bash
# Login
curl -X POST /auth/login -d '{"username":"admin","password":"admin"}'
# Returns: {"access_token": "...", "token_type": "bearer"}

# Use token
curl -H "Authorization: Bearer <token>" /v1/chat/completions
```

### API Keys
```bash
# Create key
curl -X POST /auth/api-keys -H "Authorization: Bearer <jwt>" \
  -d '{"name":"my-app","scopes":["chat:completions"]}'

# Use key
curl -H "Authorization: Bearer cm_xxxxxxxx" /v1/chat/completions
```

## Key Management

- Keys are hashed (SHA-256) before storage
- Keys can be revoked instantly
- Keys support scoped permissions
- Optional expiration dates

## Multi-Tenant Isolation

Each tenant's cache is namespaced:
- No cross-tenant data leakage
- Tenant-scoped vector search
- Per-tenant analytics

## Production Checklist

- [ ] Change `SECRET_KEY` to a strong random value
- [ ] Set `OPENAI_API_KEY` via Kubernetes Secret
- [ ] Enable TLS on ingress
- [ ] Restrict CORS origins
- [ ] Enable rate limiting
- [ ] Monitor auth failures
