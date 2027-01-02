# NovaWorks PeopleOps official readiness report

**Disposition: Ready for local submission review against CodeBasics Assignment 05.** The official assignment document was read from the cohort archive. The [compliance matrix](assignment_compliance.md) maps its mandatory deliverables, minimum passing requirements, weighted criteria and automatic failure conditions.

## Observed results

| Suite | Pass | Fail | Blocked | Skipped | Evidence |
|---|---:|---:|---:|---:|---|
| Backend pytest | 81 | 0 | 0 | 0 | [Backend output](../submission-evidence/backend.txt) |
| Playwright browser regression | 59 | 0 | 0 | 6 | [Browser cases](../submission-evidence/browser.json) |
| SQL and security regression | 28 | 0 | 0 | 8 | [SQL and security cases](../submission-evidence/sql-security.json) |
| Integration regression | 21 | 0 | 0 | 1 | [Integration cases](../submission-evidence/integration.json) |
| Targeted Copilot workflow and policy | 9 | 0 | 0 | 0 | [Copilot cases](../submission-evidence/copilot.json) |
| Live-model rubric checks | 6 | 0 | 0 | 0 | [Model-backed cases](../submission-evidence/model-backed.json) |
| Role-aware Playwright controls | 3 | 0 | 0 | 0 | [UI role checks](../submission-evidence/role-ui.json) |
| Production build and clean installation | Passed | | | | [Frontend build](../submission-evidence/frontend-build.txt) and [clean install](../submission-evidence/clean-install.json) |

The 207 passing cases overlap across suites. Skips are the suites’ explicit exclusions for destructive or live-data scenarios, deeper isolation, and a placeholder for manual assignment review. The isolated integration and targeted suites verify the covered workflow and access cases separately. Backend output includes Chroma dependency deprecations and warnings from the action test mocks.

## Findings and fixes

- Manager employee and project-assignment queries now filter to the manager and direct reports. Real-model results for both matched independent SQLite baselines. A manager additionally sees tickets assigned to them and pending leave in the existing HRMS approval queue. Admin raw SQL was returned for a verified read-only query, and manager raw SQL remained hidden.
- All five core policy answers matched their cited source sentences. The live model combined facts from two policy documents, refused an unsupported question with no citations, and answered from a policy whose assistant-directed instruction was removed during ingestion. A targeted regression reproduced the initial document instruction failure before the guard was added.
- Confirmed leave, ticket, announcement, project, policy upload and employee lifecycle actions call authenticated HRMS endpoints. The synthetic action suite verified persisted updates, missing-confirmation and role denials, and audit records. The deactivation check also rejected an existing token.
- The archive installed into a separate Compose project. The test built both images, migrated an empty SQLite database to revision 0017, seeded synthetic fixtures, opened the frontend login, authenticated a demo employee, verified a grounded policy response and passed all nine targeted checks. The final ZIP’s source digest is checked against the clean-install evidence.

## Credentials and data

The redacted review covered text blobs in 13 local commits reachable through refs and reflogs. Provider-token, private-key, JWT and credentialed database URL searches returned no matches. Historical candidate references were reviewed as development placeholders, a provisioned synthetic demo login password, or runtime variables. No real committed credential was identified within that scope. The scan excludes binaries and credentials without a recognized format. [Redacted findings](../submission-evidence/secret-scan.json)

The ZIP omits environment files containing local settings, databases, uploaded records, Chroma caches, Git metadata and legacy archives. Only synthetic evidence is included.

## Playwright screenshots

- [Work-from-home policy and cited source](../submission-evidence/screenshots/policy-wfh.png)
- [Data-security policy and cited source](../submission-evidence/screenshots/policy-security.png)
- [Administrator action commands and policy upload](../submission-evidence/screenshots/hr-actions.png)

## Remaining limitations

No mandatory defect was reproduced in the final covered cases. Model evaluation covers the documented local provider and synthetic cases. It does not establish safety or correctness for every model output or document instruction. The browser suite covers page and Copilot smoke cases, while the integration and targeted tests cover selected mutations. Audit logging and upstream business writes use separate transactions.

## Documentation

- [Setup and model configuration](../README.md)
- [Architecture and API contracts](ai_architecture.md)
- [Permissions matrix](ai_permissions_matrix.md)
- [Evaluation results and exact model cases](ai_eval_results.md)
- [Official assignment compliance matrix](assignment_compliance.md)
