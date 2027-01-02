# AI implementation and API contracts

The Next.js Copilot sends an authenticated request to FastAPI. The selected chat mode identifies the intent. The backend rechecks the caller’s permissions, invokes the appropriate component and records the outcome in the AI audit table. The existing authenticated HRMS endpoints own validation and business writes.

```mermaid
flowchart LR
    UI[Next.js Copilot] --> API[FastAPI chat endpoints and bearer auth]
    API --> POLICY[Policy retrieval and cited answers]
    API --> SQL[Validated and role-scoped SELECT]
    API --> ACTION[Validated and confirmed HR tools]
    POLICY --> INDEX[Chroma policy index]
    POLICY --> MODEL[OpenAI-compatible provider]
    SQL --> MODEL
    SQL --> DB[(SQLite)]
    ACTION --> HRMS[Authenticated HRMS APIs]
    HRMS --> DB
    API --> AUDIT[AI audit records]
    AUDIT --> DB
```

## Model and configuration

The official model-backed QA run uses Ollama serving Qwen2.5 3B locally through its OpenAI-compatible interface. The application also accepts compatible providers through `OPENAI_BASE_URL`, `OPENAI_MODEL` and `OPENAI_API_KEY`. The local service needs a nonempty client placeholder to enable the integration. Keep production credentials in a local environment file or a deployment secret store. Set `JWT_SECRET_KEY` privately for continuity across API restarts and workers. The local single-process demo otherwise uses an ephemeral key.

`DATABASE_URL` configures SQLite. `POLICY_VECTOR_DIR` sets the Chroma location. The API uses `POLICY_UPLOAD_DIR` for stored policies and `INTERNAL_API_BASE_URL` for authenticated tools. `FRONTEND_ORIGIN` is the accepted browser origin. The Compose variables `HRMS_WEB_ORIGIN`, `HRMS_API_URL`, `HRMS_WEB_PORT` and `HRMS_API_PORT` allow a separate installation.

## Endpoints

Each endpoint requires an active user and a bearer token. Chat JSON accepts `{"message":"…"}` or `{"content":"…"}`. Responses use the existing HRMS success envelope.

| Endpoint | Successful response | Authorization and errors |
|---|---|---|
| `POST /api/v1/chat/policy` | `answer`, `sources`, `grounded` | Unverified answers have empty sources. Admin-only summary by policy ID returns 403 for other roles. Unexpected provider failures return a generic 503. |
| `POST /api/v1/chat/sql` | `answer`, `rows`, `sql` | SQL text is admin-only. Unsafe or failed queries return a safe 400 message. |
| `POST /api/v1/chat/actions` | `status`, `message`, and the HRMS result on success | Unsupported, incomplete, denied and rejected commands return application statuses. |
| `POST /api/v1/chat/actions/policy-upload` | `status`, `message` with the policy ID on success | Multipart fields `title`, `category`, `confirmed` and `file`. Admin-only with an explicit upload confirmation. |
| `POST /api/v1/chat/router` | `intent`, `confidence` | Optional classifier. The frontend also supports selecting a task directly. |

## Security decisions and limitations

- Policy ingestion extracts text and PDF pages and indexes overlapping chunks using Chroma and deterministic hash-based token embeddings. Exact demo policy statements preserve source wording. The model receives retrieved excerpts as untrusted data. Synthesis must return evidence quotes that match retrieved text. Citations are rendered from verified source IDs. Insufficient context produces a refusal with no sources. Matching a quote mechanically does not prove entailment for every model-generated claim.
- Trusted plans handle common self-service prompts. Generated SQL must pass SELECT, projection, table, restricted-field and row-limit checks. Manager SQL scopes employee-related rows before execution. Employee SQL is limited to approved self-service and catalog plans. Provider quality can affect the success of unusual questions.
- HR mutations reuse authenticated FastAPI endpoints and their Pydantic request schemas. Copilot validates the command, role and confirmation before forwarding the caller’s token. Manager action access follows the existing HRMS endpoints, including the shared pending approval queue.
- Successful and unsuccessful authenticated interactions capture actor, role, redacted message, intent, attempted tool, outcome and available record IDs. The audit record is a separate transaction from a business mutation. Secrets and sensitive payroll references are redacted from audit messages.
