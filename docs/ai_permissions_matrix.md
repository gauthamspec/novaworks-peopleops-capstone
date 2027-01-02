# Copilot permissions matrix

| Capability | Employee | Manager | Admin |
|---|---|---|---|
| Ask policy questions and view citations | Yes | Yes | Yes |
| Read own profile, tickets, leave and projects | Yes | Yes | Yes |
| Read general project and department catalogs | Project catalog | Yes | Yes |
| Read another employee’s leave balance | Denied | Direct reports | Allowlisted data |
| Read a project’s employee assignments | Own | Own and direct reports | Allowlisted data |
| Search employees by skill or view job history | Denied beyond approved self-service | Own and direct reports | Allowlisted data |
| Read pending leave approvals | Own request status | HRMS approval queue | HRMS approval queue |
| Read other ticket rows in Copilot SQL | Denied | Direct reports and tickets assigned to manager | Allowlisted data |
| View generated SQL | Denied | Denied | Yes |
| Read payroll, passwords, bank, PAN or forbidden profile fields in Copilot SQL | Denied | Denied | Denied |
| Submit own leave or create own ticket | Confirm | Confirm | Confirm |
| Approve/reject leave, assign/update tickets, create announcements, assign employees to projects | Denied | Confirm and pass HRMS API checks | Confirm and pass HRMS API checks |
| Create projects, upload policies, summarize by policy ID or manage employee lifecycle in Copilot | Denied | Denied | Confirm mutations |

The manager’s team means themselves and their direct reports. Department, skill and project catalogs are shared metadata. The shared pending approval queue is the exception for leave request history because the existing HRMS workflow authorizes managers to review pending requests. For ticket reads, the manager may also see tickets assigned to them. Ordinary HRMS endpoints independently enforce their existing business authorization. UI role hints are advisory. Backend rules determine access.
