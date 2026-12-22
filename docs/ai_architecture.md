# CB Nest PeopleOps AI Copilot

## Architecture

```text
Next.js /ai-copilot
   | JWT bearer token
   v
FastAPI /api/v1/chat/{policy,sql,actions,router}
   | authenticated Employee context + role guardrails
   +--> Policy RAG: HRPolicy rows/files -> chunk -> deterministic local embeddings -> ranked evidence -> extractive answer + sources
   +--> SQL Agent: natural-language intent map -> approved SELECT plan -> SQL validator -> bounded read-only execution
   +--> Action Agent: structured extraction -> existing /leaves and /tickets HTTP APIs with the caller's JWT
   +--> Audit service: ai_audit_logs (redacted message, intent, tool, status)
```

## Model/provider

The starter implementation is intentionally provider-independent and does not require an API key. Retrieval uses deterministic hashed bag-of-words vectors and answers are extractive from retrieved policy evidence. SQL routing uses a small set of explicit query plans rather than allowing an LLM to execute arbitrary generated SQL. This makes the local capstone reproducible and safe. A production deployment can replace the embedding and answer-generation adapters with an approved embedding/LLM provider while retaining the evidence-only prompt contract and validators.

## Endpoints

All endpoints require `Authorization: Bearer <access_token>` and accept `{ "role": "user", "content": "..." }`.

- `POST /api/v1/chat/policy`: grounded policy answer and source metadata.
- `POST /api/v1/chat/sql`: supported HR query, optional SQL (manager/admin only), and rows.
- `POST /api/v1/chat/actions`: leave submission or ticket creation via existing HRMS endpoints.
- `POST /api/v1/chat/router`: lightweight intent classification.

## Setup

1. Copy `backend/.env.example` to `backend/.env` and set a unique `JWT_SECRET_KEY`.
2. Install backend requirements and run `alembic upgrade head` from `backend/`.
3. Start API with `uvicorn app.main:app --reload --port 8000` from `backend/`.
4. Copy `frontend/.env.example` to `frontend/.env.local`, set `NEXT_PUBLIC_API_BASE_URL=http://localhost:8000`, install npm dependencies, and run `npm run dev`.
5. Sign in to CB Nest and open `/ai-copilot`.

## Environment variables

- `DATABASE_URL`: SQLAlchemy async database URL.
- `JWT_SECRET_KEY`: required unique secret for signed tokens.
- `INTERNAL_API_BASE_URL`: optional base URL used by action tools (defaults to `http://127.0.0.1:8000`).
- `POLICY_UPLOAD_DIR`: policy document storage directory.

## Security decisions

- All chat endpoints use the existing `get_current_user` JWT dependency.
- SQL execution is limited to a single SELECT against an explicit allowlist; destructive keywords, comments, restricted columns, unknown tables, and multi-statements are rejected. Queries are capped at 100 rows.
- Employees may query their own project assignments; broad employee skill/project searches are restricted to manager/admin.
- Employee leave and ticket creation call existing authenticated APIs. AI agents never issue INSERT/UPDATE/DELETE statements against business tables.
- Sensitive employee columns are blocked from SQL selection for every role.
- Every interaction is audited; obvious account/PAN/password-like values are redacted from stored message text.

## Known limitations

- SQL agent supports a deliberately bounded set of query intents, not arbitrary NL-to-SQL.
- Local embeddings are deterministic lexical vectors, not semantic transformer embeddings; the index is rebuilt per request.
- Scanned PDFs without extractable text are skipped.
- Action parsing currently supports explicit ISO dates for leave and simple ticket creation. Approval/announcement workflows request completion in the existing HRMS UI rather than bypassing service-layer rules.
- Configure `INTERNAL_API_BASE_URL` to a reachable API origin in non-local deployments.
