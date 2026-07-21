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
3. Include:
   - Description of the vulnerability
   - Steps to reproduce
   - Potential impact
   - Suggested fix (if any)

## Response Timeline

- Acknowledgment: within 48 hours
- Initial assessment: within 1 week
- Fix or mitigation: within 2 weeks for critical issues

## Security Best Practices

When deploying CacheMind:

- Change `SECRET_KEY` to a strong random value
- Use API keys with minimum required scopes
- Enable TLS on ingress
- Restrict CORS origins in production
- Use Kubernetes Secrets for sensitive config
- Enable rate limiting at the load balancer level

## Scope

The following are in scope:
- Authentication bypass
- Authorization bypass
- Cache data leakage across tenants
- Remote code execution
- Injection vulnerabilities

The following are out of scope:
- Denial of service (report but no fix guarantee)
- Social engineering
- Physical attacks
