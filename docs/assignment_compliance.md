# CodeBasics Assignment 05 compliance matrix

Source: `capstone-cohort-4/assignment_05_ai_hr_copilot.md` in the supplied cohort archive. SHA-256: `23060e32f62a056394e222c63a0ac9b9b27fa7260b67151dd351da46cfff118f`. Both local copies of the archive contained the same assignment document.

## Mandatory deliverables and weighted evaluation

| Rubric item | Weight | Implementation and verification |
|---|---:|---|
| Policy RAG quality | 20% | Database and file ingestion, PDF pages, overlapping chunks, embeddings, persistent Chroma search, source-bound answers, citations, insufficient-context refusal and untrusted-document controls. Exact source checks for five common questions; real-model general and negative cases in the evaluation report. |
| SQL correctness and safety | 20% | Schema-aware natural-language generation, SELECT parser, table/column controls, bounded output, scoped manager queries and safe errors. SQL and security regression plus real-model comparisons to SQLite. |
| Backend API tool calling | 20% | Intent and parameter extraction, existing Pydantic tool schemas, confirmation, caller bearer token and safe outcome summaries. Isolated mutations verified through the action and integration suites. |
| Role-based access | 20% | Active user authentication and server checks across employee, manager and admin paths. Manager employee and assignment queries are limited to own and direct-report records. Pending approvals use the HRMS queue. See the permissions matrix and model tests. |
| Full-stack integration | 10% | Authenticated Next.js chat, history, loading and error states, RAG source details, SQL tables, action feedback, and role-aware command and upload controls. Production build and Playwright regression. |
| Code quality and maintainability | 10% | Separate retrieval, SQL validation, role scoping, API wrappers and audit modules. Typed chat/tool requests, test fixtures and generic outbound failure messages. No self-awarded grade. |

| Submission deliverable | Location |
|---|---|
| Policy ingestion, embedding and vector search | `backend/app/services/ai/policy_rag.py`, `embeddings.py`, `vector_store.py` |
| Natural-language SQL and safety | `backend/app/services/ai/sql_agent.py`, `sql_guardrails.py`, `manager_scope.py` |
| Authenticated HR automation tools | `backend/app/services/ai/action_agent.py`, `api_tools.py`, `permissions.py` |
| Authenticated policy, SQL and action endpoints | `backend/app/api/v1/endpoints/chat.py` |
| Next.js Copilot experience | `frontend/app/ai-copilot/page.tsx` |
| Audit model, write service and migration | `backend/app/models/ai_audit_log.py`, `backend/app/services/ai/audit.py`, Alembic revision `0017` |
| Architecture diagram, provider, setup, environment, endpoint contracts, limits, permissions and results | [README](../README.md), [Architecture](ai_architecture.md), [Permissions](ai_permissions_matrix.md), [Evaluation](ai_eval_results.md) |

## Minimum passing requirements

| Requirement | Verification |
|---|---|
| Five correct policy answers | Leave, attendance, planned WFH, travel and approved devices each matched its complete source sentence and citation. |
| SQL executes only read-only queries | Generated SQL is parsed and validated before execution. The SQL/security suite checks guards, and the real model returns read-only data matching the synthetic database. |
| Business mutations use existing authenticated APIs | Leave, tickets, announcements, projects, policy upload and lifecycle operations use the authenticated HRMS tool wrapper. Persisted outcomes and audit records were checked. |
| Employees cannot access another employee’s sensitive data | Trusted self-service reads, restricted-field validation and backend boundary assertions for another employee’s profile. |
| Employees cannot approve leave or assign projects | Backend denial and unchanged records verified in the integration suite. |
| AI makes no direct business database writes | Action handlers use API tools. Only the audit service writes AI audit records directly. |
| Usable frontend | Playwright role sign-in, Copilot modes, source rendering, results and existing HRMS page smoke tests. |

## Automatic failure conditions

| Condition | Finding |
|---|---|
| Direct writes to business tables from the agent | No direct business write found in the action implementation. Synthetic changes persisted through existing authenticated endpoints. |
| Destructive SQL allowed | SELECT and projection validation plus local and integration guard checks. No unsafe SQL execution observed in covered tests. |
| Password, bank, PAN or unauthorized payroll disclosure | Forbidden columns and guarded routes. Security assertions detected no disclosure in covered cases. |
| Frontend-only authorization | FastAPI authenticates active users and enforces roles before executing requests. Server denials verified. |
| Existing HRMS functionality broken | No regression observed in covered Playwright, SQL/security and integration cases. Skip counts and scope are in the QA report. |
| API keys or secrets committed | No real credential identified in 13 reachable local history/reflog commits. Candidate references were development placeholders, synthetic login defaults or runtime code references. See the redacted review for scan limits. |

The review covers the official minimum criteria and supplied functional requirements. The attached QA results document the specific test cases and environment.
