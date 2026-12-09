# 0001. Start as a modular monolith plus workers

- Status: Accepted
- Date: 2026-12-10

## Context

LifeOS is built by one developer. It needs chat, RAG, integrations,
approvals and memory. Microservices would add networking, deployment
and data-consistency work before the product has any users.

## Decision

Build one FastAPI application with internal modules (users, workspaces,
documents, rag, agents, integrations, approvals, memory, audit) plus one
separately deployable worker for background jobs. Each module owns its
tables; other modules use its Python interface instead of querying
those tables directly.

## Consequences

- Good: one deployment, one database, simple local development and debugging.
- Good: clear module boundaries make a later split possible (plan §4.3).
- Cost: needs discipline to never bypass a module's interface.
- Cost: the whole API scales as one unit.