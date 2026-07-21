# Security Policy

## Supported Versions

| Version | Supported |
|---|---|
| 2.0.x | Yes |
| 1.x | No |

## Reporting a Vulnerability

If you discover a security vulnerability, please report it responsibly:

1. **Do NOT** open a public GitHub issue
2. Email: security@cachemind.dev (or open a private security advisory)
3. Include: description, steps to reproduce, potential impact, suggested fix

## Response Timeline

- Acknowledgment: 48 hours
- Initial assessment: 1 week
- Fix for critical issues: 2 weeks

## Security Best Practices

When deploying CacheMind:

- Change `SECRET_KEY` to a strong random value
- Use API keys with minimum required scopes
- Enable TLS on ingress
- Restrict CORS origins in production
- Use Kubernetes Secrets for sensitive config
- Enable rate limiting at the load balancer
