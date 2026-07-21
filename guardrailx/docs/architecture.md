# GuardRailX — Architecture

## System Overview

```
         Client
           │
           ▼
    ┌──────────────┐
    │  GuardRailX  │◄── JWT / API Key Auth
    │   Gateway    │
    └──────┬───────┘
           │
    ┌──────▼──────────────────────────┐
    │      Security Orchestrator      │
    │                                 │
    │  ┌───────────┐ ┌───────────┐   │
    │  │ Injection │ │Jailbreak  │   │
    │  │ Detector  │ │ Detector  │   │
    │  └───────────┘ └───────────┘   │
    │  ┌───────────┐ ┌───────────┐   │
    │  │    PII    │ │  Policy   │   │
    │  │ Detector  │ │  Engine   │   │
    │  └───────────┘ └───────────┘   │
    └──────┬──────────────────────────┘
           │
    ┌──────▼──────┐
    │  Decision   │
    │  ALLOW /    │
    │  BLOCK /    │
    │  MASK       │
    └──────┬──────┘
           │
    ┌──────▼──────┐
    │  LLM APIs   │
    └─────────────┘
```

## Security Scan Flow

1. **Input received** — user message extracted
2. **Injection scan** — regex pattern matching for known injection vectors
3. **Jailbreak scan** — DAN, role-play, bypass pattern detection
4. **PII scan** — regex + confidence scoring for sensitive data
5. **Policy evaluation** — verdict checked against active policy rules
6. **Action** — ALLOW (forward to LLM), BLOCK (reject), or MASK (redact PII)
7. **Logging** — event recorded for audit trail

## Risk Scoring

| Score | Level | Action |
|---|---|---|
| 0-30 | SAFE/LOW | Allow |
| 30-50 | MEDIUM | Allow (log) |
| 50-70 | HIGH | Warn |
| 70-100 | CRITICAL | Block |
