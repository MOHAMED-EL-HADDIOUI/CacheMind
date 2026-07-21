# Security

## Authentication

CacheMind supports two auth methods:

### JWT Tokens
```bash
curl -X POST /auth/login -d '{"username":"admin","password":"admin"}'
curl -H "Authorization: Bearer <token>" /v1/chat/completions
```

### API Keys
```bash
curl -X POST /auth/api-keys -H "Authorization: Bearer <jwt>" \
  -d '{"name":"my-app","scopes":["chat:completions"]}'
curl -H "Authorization: Bearer cm_xxxxxxxx" /v1/chat/completions
```

## Key Management

- Keys hashed (SHA-256) before storage
- Revocable instantly
- Scoped permissions
- Optional expiration

## Multi-Tenant Isolation

- Namespace-scoped vector search
- No cross-tenant data leakage
- Per-tenant analytics

## Production Checklist

- [ ] Change `SECRET_KEY` to strong random value
- [ ] Set `OPENAI_API_KEY` via Kubernetes Secret
- [ ] Enable TLS on ingress
- [ ] Restrict CORS origins
- [ ] Enable rate limiting
- [ ] Monitor auth failures
