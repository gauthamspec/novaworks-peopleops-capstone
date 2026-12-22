# AI evaluation results

## Automated checks

| Check | Expected result | Status |
|---|---|---|
| SELECT query receives row cap | LIMIT 100 appended | Covered by unit test |
| DROP statement | Blocked | Covered by unit test |
| Multi-statement SELECT + DELETE | Blocked | Covered by unit test |
| Bank account column selection | Blocked | Covered by unit test |
| Unknown payroll table | Blocked | Covered by unit test |
| SQL comment injection | Blocked | Covered by unit test |
| Embedding determinism | Identical input produces identical vector | Covered by unit test |

## Manual acceptance checklist

- [ ] Sign in as employee, manager, and admin and verify role-specific responses.
- [ ] Load the sample HR policy files and verify at least five policy prompts against the actual policy text.
- [ ] Verify ongoing project, Python skill, FastAPI skill, and own project queries against seeded data.
- [ ] Submit a test leave request and verify it appears in the existing Leaves module.
- [ ] Create a test ticket and verify it appears in the existing Tickets module.
- [ ] Confirm audit rows are created for all four chat routes.

No live database or model-provider evaluation is claimed by this document; complete the manual checklist in the target deployment before submission.
