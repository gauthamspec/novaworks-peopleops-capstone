# AI permissions matrix

| Capability | Employee | Manager | Admin |
|---|---|---|---|
| Policy questions | Yes | Yes | Yes |
| Own project assignments | Yes | Yes | Yes |
| Broad employee skill/project search | No | Yes | Yes |
| Raw SQL shown | No | Yes | Yes |
| Submit own leave | Yes | Yes | Yes |
| Create own support ticket | Yes | Yes | Yes |
| Approve/reject leave | No | Yes (existing UI/API workflow) | Yes (existing UI/API workflow) |
| Create announcement | No | Yes (requires title/body workflow) | Yes (requires title/body workflow) |
| Bank/PAN/password/salary fields | Never | Never | Never through AI SQL |

Authorization is enforced in FastAPI services, not only in the frontend. All state changes must pass through existing HRMS APIs.
