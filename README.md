# LifeOS — Personal AI Action Agent

LifeOS helps you find information across your own documents and connected
tools, understand it with source references, and complete approved
actions such as creating calendar events.

## MVP scope

1. **Ask my documents**: upload PDF, DOCX, TXT or Markdown; get answers with citations.
2. **Search my email**: connect Gmail read-only; search and summarize.
3. **Manage my calendar**: connect Google Calendar; events are created only after explicit approval.

Not in the MVP: sending or deleting email, autonomous purchases, open web
browsing, multi-agent swarms, mobile apps, SSO, billing.

## Core principle

The model may interpret intent and propose a plan. The backend owns
identity, permissions, data isolation, approval, validation, execution
and audit.

## Planned layout

| Path              | Purpose                              |
|-------------------|--------------------------------------|
| `apps/web`        | Next.js frontend                     |
| `services/api`    | FastAPI modular monolith             |
| `services/worker` | Background job consumers             |
| `infra`           | Terraform and Docker                 |
| `tests`           | Security and evaluation tests        |
| `docs`            | Plan, architecture, decisions (ADRs) |

## Status

Milestone 0: project setup. See [TASKS.md](TASKS.md).

## Docs

- [Implementation plan](docs/implementation-plan.md)
- [Architecture](docs/architecture.md)
- [Decisions](docs/decisions/)