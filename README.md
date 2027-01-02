# NovaWorks PeopleOps Copilot

NovaWorks extends the CodeBasics CB Nest HRMS with cited policy answers, role-scoped HR queries, and confirmed actions through authenticated HRMS APIs. The application uses Next.js, FastAPI, SQLite, and Chroma.

## Run the synthetic demo

Use a fresh copy of the source and Docker Compose v2. From PowerShell:

```powershell
Copy-Item backend/.env.example backend/.env
New-Item -ItemType Directory -Force backend/storage | Out-Null
$env:HRMS_DEMO_PASSWORD = [Guid]::NewGuid().ToString("N")
docker compose up -d --build
docker compose exec api alembic upgrade head
docker compose exec -e HRMS_DEMO_PASSWORD api python -m scripts.seed
```

Open [the HRMS](http://localhost:3000) or [the API reference](http://localhost:8000/docs). Sign in as `admin@mock-hrms.dev`, `manager@mock-hrms.dev` or `employee@mock-hrms.dev` using the demo password you set. To retrieve it during the demo, use `$env:HRMS_DEMO_PASSWORD` in the same PowerShell session. Seeding requires an empty migrated database. Use a separate copy and distinct ports for an existing HRMS installation.

For broader policy synthesis and dynamic SQL, set `OPENAI_API_KEY`, `OPENAI_BASE_URL`, and `OPENAI_MODEL` in `backend/.env`, then recreate the API service. Use a stable private `JWT_SECRET_KEY` across restarts or workers. When unset, the single-process demo generates an ephemeral signing key.

## Try the Copilot

- **Ask HR Policy.** Ask what approval is required for work from home or which devices may access sensitive company data. Expand **View policy sources** for the supporting excerpts.
- **People & Projects.** As an employee, ask “What is the status of my tickets?” or “What is my leave balance?” As a manager, ask “List my direct reports.” As an admin, ask “List ongoing projects.”
- **Automate HR Task.** Review a command and add `confirm` before submitting. Examples and the administrator policy upload form appear below the chat. To summarize an uploaded policy, use `summarize policy <id>` in **Ask HR Policy**.

Restore or re-enter your demo password after opening a new shell. Use synthetic records when reproducing QA scenarios.

## Verification and handoff

- [Architecture](docs/ai_architecture.md)
- [Permissions matrix](docs/ai_permissions_matrix.md)
- [Evaluation results](docs/ai_eval_results.md)
- [Assignment compliance matrix](docs/assignment_compliance.md)
- [QA report](docs/qa_report.md)

## Reproduce the model-backed checks

For local evaluation, start Ollama and make Qwen2.5 3B available. Set the following in the isolated demo's `backend/.env` before starting its API:

```dotenv
OPENAI_BASE_URL=http://host.docker.internal:11434/v1
OPENAI_MODEL=qwen2.5:3b
OPENAI_API_KEY=local-ollama
```

The host address shown is the Docker Desktop route used in the verified run. Use the address reachable from your API container. Ollama accepts the nonsecret client placeholder shown above. The [architecture document](docs/ai_architecture.md) lists endpoint contracts, environment variables, controls and limitations.
