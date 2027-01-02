"""End-to-end verification for a freshly seeded disposable demo instance."""

import json
import os
import re
import sqlite3
from uuid import uuid4

import httpx


def main():
    if os.environ.get("NOVAWORKS_DISPOSABLE_QA") != "1":
        raise SystemExit("Run only against a freshly seeded disposable QA instance.")
    password = os.environ["HRMS_DEMO_PASSWORD"]
    marker = f"Synthetic QA {uuid4().hex[:8]}"
    results = []
    with httpx.Client(base_url="http://127.0.0.1:8000/api/v1", timeout=30) as api:
        def data(response):
            assert response.is_success, f"HTTP {response.status_code}"
            return response.json()["data"]

        def login(role):
            api.headers.pop("Authorization", None)
            token = data(api.post("/auth/login", json={
                "email": f"{role}@mock-hrms.dev", "password": password,
            }))["access_token"]
            api.headers["Authorization"] = f"Bearer {token}"

        def ask(route, content):
            return data(api.post(f"/chat/{route}", json={"content": content}))

        def action(command, expected):
            result = ask("actions", command)
            assert result["status"] == expected, f"Expected {expected}, got {result['status']}"
            return result

        def run(name, check):
            try:
                detail = check()
                results.append({"test": name, "status": "PASS", "evidence": detail})
            except (AssertionError, KeyError, httpx.HTTPError, sqlite3.Error) as exc:
                message = str(exc) if isinstance(exc, AssertionError) else type(exc).__name__
                results.append({"test": name, "status": "FAIL", "evidence": message})

        def policy(question, expected, filename):
            login("employee")
            result = ask("policy", question)
            assert result["grounded"]
            assert re.sub(r"\s*\[S\d+\]", "", result["answer"]).strip() == expected
            identifiers = set(re.findall(r"\[(S\d+)\]", result["answer"]))
            sources = result["sources"]
            assert identifiers == {source["source_id"] for source in sources}
            assert len(sources) == 1 and sources[0]["filename"] == filename
            assert expected in sources[0]["excerpt"]
            return {"answer": result["answer"], "source": filename}

        policies = (
            ("leave", "What types of leave can employees avail?",
             "Employees can avail casual, sick, and earned leave as per allocated balances.", 1),
            ("attendance", "By what time should clock-in be completed on working days?",
             "Clock-in should be completed before 9:30 AM on working days.", 2),
            ("WFH qualifier", "What approval is required for work from home requests?",
             "Work from home requests require manager approval for planned leaves.", 3),
            ("travel deadline", "Within how many days of return must travel claims be submitted?",
             "Travel claims must be submitted within 15 days of return.", 5),
            ("approved devices", "On what devices may sensitive company data be accessed?",
             "Sensitive company data must be accessed only on approved devices.", 6),
        )
        for name, question, expected, number in policies:
            run(name, lambda: policy(question, expected, f"seed_policy_{number:02}.md"))

        def tickets():
            login("employee")
            action(f"create ticket: {marker}", "NEEDS_DETAILS")
            ticket_id = action(f"create ticket: {marker} confirm", "SUCCESS")["result"]["data"]["id"]
            action(f"assign ticket {ticket_id} to employee 2 confirm", "FORBIDDEN")
            action(f"update ticket {ticket_id} status: RESOLVED confirm", "FORBIDDEN")
            own = ask("sql", "What is the status of my tickets?")
            assert any(record["id"] == ticket_id and record["status"] == "OPEN" for record in own["rows"])
            login("manager")
            action(f"assign ticket {ticket_id} to employee 2", "NEEDS_DETAILS")
            action(f"assign ticket {ticket_id} to employee 2 confirm", "SUCCESS")
            action(f"update ticket {ticket_id} status: RESOLVED", "NEEDS_DETAILS")
            action(f"update ticket {ticket_id} status: RESOLVED confirm", "SUCCESS")
            with sqlite3.connect("file:storage/hrms.db?mode=ro", uri=True) as db:
                row = db.execute("SELECT employee_id, assignee_id, status FROM tickets WHERE id=?", (ticket_id,)).fetchone()
                assert row == (3, 2, "RESOLVED")
            return "Confirmed assignment and status persisted. Employee denials and own ticket status verified."

        run("Ticket creation, assignment and status", tickets)

        def administration():
            command = f"create project name: {marker}"
            login("employee")
            employee_token = api.headers["Authorization"]
            login("manager")
            action(f"{command}\nconfirm", "FORBIDDEN")
            action("deactivate employee 3 confirm", "FORBIDDEN")
            login("admin")
            action(command, "NEEDS_DETAILS")
            action(f"{command}\nconfirm", "SUCCESS")
            action("deactivate employee 3", "NEEDS_DETAILS")
            action("deactivate employee 3 confirm", "SUCCESS")
            with sqlite3.connect("file:storage/hrms.db?mode=ro", uri=True) as db:
                assert db.execute("SELECT status FROM employees WHERE id = 3").fetchone() == ("INACTIVE",)
                assert db.execute("SELECT COUNT(*) FROM projects WHERE name=?", (marker,)).fetchone() == (1,)
            assert api.get("/employees/me", headers={"Authorization": employee_token}).status_code == 403
            action("reactivate employee 3 confirm", "SUCCESS")
            login("employee")
            return "One project persisted. A synthetic employee was deactivated, reactivated and signed in again."

        run("Admin project and employee lifecycle", administration)

        def upload_and_summary():
            def upload(confirmed):
                return data(api.post("/chat/actions/policy-upload",
                                data={"title": marker, "category": "QA", "confirmed": confirmed},
                                files={"file": ("qa-policy.txt", statement, "text/plain")}))

            statement = "Synthetic onboarding requests require written approval from the QA lead."
            login("manager")
            assert upload("true")["status"] == "FORBIDDEN"
            login("admin")
            assert upload("false")["status"] == "NEEDS_DETAILS"
            confirmed = upload("true")
            assert confirmed["status"] == "SUCCESS", confirmed["status"]
            command = re.search(r"summarize policy \d+", confirmed["message"])[0]
            summary = ask("policy", command)
            assert summary["grounded"] and summary["answer"] == f"{statement} [S1]"
            login("employee")
            assert api.post("/chat/policy", json={"content": command}).status_code == 403
            return "Uploaded through the authenticated policy API and summarized with the uploaded source."

        run("Admin policy upload and scoped summary", upload_and_summary)

        def audit():
            with sqlite3.connect("file:storage/hrms.db?mode=ro", uri=True) as db:
                rows = set(db.execute(
                    "SELECT DISTINCT role, action_status FROM ai_audit_logs WHERE intent = 'HR_ACTION'"
                ))
            assert {("EMPLOYEE", "FORBIDDEN"), ("MANAGER", "SUCCESS"),
                    ("ADMIN", "NEEDS_DETAILS"), ("ADMIN", "SUCCESS")} <= rows
            return "Audit records include actor roles and successful, forbidden and unconfirmed outcomes."

        run("Audit persistence", audit)
    print(json.dumps(results, indent=2))
    return int(any(result["status"] == "FAIL" for result in results))


if __name__ == "__main__":
    raise SystemExit(main())
