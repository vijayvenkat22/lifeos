# Architecture

## Overview

```mermaid
flowchart LR
    User((User)) --> Web[Next.js web app]
    Web -- sign in --> Cognito[Amazon Cognito]
    Web -- HTTPS + JWT --> API[FastAPI modular monolith]
    API -. JWT signing keys .-> Cognito
    API --> DB[(PostgreSQL + pgvector)]
    API --> S3[(S3 private documents)]
    API --> Queue[[SQS jobs]]
    Queue --> Worker[Worker service]
    Worker --> S3
    Worker --> DB
    API --> Bedrock[Amazon Bedrock LLM + embeddings]
    Worker --> Bedrock
    API --> Secrets[Secrets Manager]
    API --> Google[Gmail and Calendar APIs]
```

## Trust boundaries

- **Browser:** untrusted. Identity comes only from a validated Cognito JWT,
  never from a user ID in request JSON.
- **LLM:** untrusted. It proposes tool calls; the backend authorizes,
  validates and executes them.
- **Documents, emails, tool outputs:** untrusted data, never instructions.

## Decisions

See [decisions/](decisions/).