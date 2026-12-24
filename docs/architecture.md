# CareFlow architecture

CareFlow is an operations and agent layer over AskEva. AskEva remains the source of truth for
WhatsApp channel, contacts, leads, templates, conversation history and shared inbox features.

```text
AskEva -> CareFlow webhook/API adapter -> normalized mirror/work queue
                                       -> domain services -> PostgreSQL
                                       -> agent orchestrator -> admin UI
AskEva <- approved template/tag actions <- CareFlow
```

The initial development stack is Python 3.12, FastAPI, Pydantic v2, SQLAlchemy/Alembic,
PostgreSQL, a Postgres-backed work queue and Docker Compose. The existing static React UI
is served by FastAPI during scaffold migration.

## Boundaries

- AskEva to CareFlow is read-only mirroring except for explicitly approved tags, attributes,
  stages and template sends.
- CareFlow owns nurses, cases, assignments, shifts, credentials and agent/audit data.
- WhatsApp messages and templates are not duplicated as independent AskEva CRM features.
- LLM services are used for classification/extraction/summarization/ranking explanations.
  Deterministic code owns scheduling, eligibility and credential checks.

## Phase 0

Phase 0 establishes repository structure, local infrastructure, CI, configuration and the
AskEva assumptions register. No live AskEva endpoint or WhatsApp send is enabled.
