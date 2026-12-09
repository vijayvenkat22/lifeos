# ADR 0002: Use PostgreSQL with pgvector

## Status
Accepted

## Context
LifeOS needs vector search for RAG.
Search results must be filtered by workspace.
We also want to minimize infrastructure costs.

## Decision
Use PostgreSQL with the pgvector extension
instead of introducing a separate vector database.

## Consequences

### Positive
- One database for relational and vector data.
- Simpler infrastructure and backups.
- Workspace filtering can happen in SQL.
- Lower operational complexity.

### Negative
- Vector search may become a bottleneck at scale.
- Scaling vector workloads independently is harder.
- May eventually require a dedicated search system.