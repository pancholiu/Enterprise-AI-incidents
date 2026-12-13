# ADR-0001: Modular monolith architecture

- **Status:** Accepted
- **Date:** 2026-11-30

## Context

The Enterprise AI Incident Assistant will grow to include RAG pipelines, semantic search, LLM orchestration, MCP integrations, AI security checks and evaluation tooling. It is built and maintained by a single developer, initially runs locally with Docker Compose, and has no independent scaling or team-ownership requirements.

Two broad options were considered:

1. **Microservices:** separate services for API, retrieval, LLM orchestration, and so on.
2. **Modular monolith:** one backend service with strict internal module boundaries.

## Decision

Use a **modular monolith**: one FastAPI backend, one React frontend and one PostgreSQL database. Responsibilities are separated by layers and modules inside the backend (`api`, `services`, `db`, `models`, `schemas`, `core`), with dependencies pointing inward.

External AI providers (LLMs, vector stores, MCP servers) will be accessed through dedicated service modules, so they can be swapped or extracted later without changing the API layer.

## Consequences

**Positive**

- Simple local development, debugging, testing and deployment (one `docker compose up`).
- No network calls, service discovery or distributed failure modes between internal components.
- Faster delivery for a single developer within the time budget.
- Clear module boundaries keep a future extraction possible if a component (e.g. document ingestion) needs to scale independently.

**Negative**

- All modules scale and deploy together.
- Boundaries are enforced by convention and code review, not by the network, so they need discipline (see [architecture.md](../architecture.md)).

**Revisit when**

- A component has clearly different scaling or runtime needs (e.g. long-running ingestion or GPU workloads).
- Independent deployment of a component becomes a real requirement.
