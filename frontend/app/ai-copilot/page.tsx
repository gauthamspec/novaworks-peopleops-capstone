
"use client";

import { useEffect, useState } from "react";
import {
  Bot,
  Send,
  Sparkles,
  ShieldCheck,
  Database,
  Trophy,
  Users,
  Award,
} from "lucide-react";

type ChatResult = {
  answer?: string;
  sources?: Array<{
    title: string;
    category: string;
    filename?: string | null;
    page?: number | null;
    excerpt?: string;
    source_id?: string;
  }>;
  sql?: string | null;
  rows?: Array<Record<string, unknown>>;
  status?: string;
  message?: string;
  result?: unknown;
};

type Message = {
  role: "user" | "assistant";
  text: string;
  data?: ChatResult;
  mode?: string;
};

const API =
  process.env.NEXT_PUBLIC_API_BASE_URL || "http://localhost:8000";

function ResultsTable({
  rows,
  hideIds = false,
  rankRows = false,
}: {
  rows: Array<Record<string, unknown>>;
  hideIds?: boolean;
  rankRows?: boolean;
}) {
  if (!rows.length) return null;

  const columns = Object.keys(rows[0]).filter(
    (column) =>
      !(
        hideIds &&
        ["department_id", "project_id", "skill_id"].includes(column)
      )
  );

  return (
    <div className="mt-4 overflow-x-auto rounded-xl border border-slate-200">
      <table className="min-w-full divide-y divide-slate-200 text-sm">
        <thead className="bg-slate-50">
          <tr>
            {rankRows && (
              <th className="px-4 py-3 text-left font-semibold text-slate-600">
                Rank
              </th>
            )}

            {columns.map((column) => (
              <th
                key={column}
                className="px-4 py-3 text-left font-semibold capitalize text-slate-600"
              >
                {column.replaceAll("_", " ")}
              </th>
            ))}
          </tr>
        </thead>

        <tbody className="divide-y divide-slate-100 bg-white">
          {rows.map((row, index) => (
            <tr key={index} className="hover:bg-slate-50">
              {rankRows && (
                <td className="px-4 py-3 font-semibold text-indigo-700">
                  #{index + 1}
                </td>
              )}

              {columns.map((column) => (
                <td
                  key={column}
                  className="px-4 py-3 text-slate-700"
                >
                  {String(row[column] ?? "—")}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function SkillRanking({
  rows,
}: {
  rows: Array<Record<string, unknown>>;
}) {
  const highest = Math.max(
    ...rows.map((row) => Number(row.employee_count || 0))
  );

  const lowest = Math.min(
    ...rows.map((row) => Number(row.employee_count || 0))
  );

  const topSkills = rows.filter(
    (row) => Number(row.employee_count || 0) === highest
  );

  return (
    <div className="mb-4 space-y-4">
      <div className="grid gap-3 sm:grid-cols-2">
        <div className="rounded-xl border border-indigo-100 bg-indigo-50 p-4">
          <div className="flex items-center gap-2 text-indigo-700">
            <Award size={18} />
            <p className="text-sm font-medium">
              Distinct skills found
            </p>
          </div>

          <p className="mt-2 text-3xl font-bold text-indigo-900">
            {rows.length}
          </p>

          <p className="mt-1 text-xs text-indigo-600">
            Skills available in the HR database
          </p>
        </div>

        <div className="rounded-xl border border-amber-200 bg-amber-50 p-4">
          <div className="flex items-center gap-2 text-amber-700">
            <Trophy size={18} />
            <p className="text-sm font-semibold">
              Highest skill adoption
            </p>
          </div>

          <p className="mt-2 text-3xl font-bold text-amber-900">
            {highest.toLocaleString("en-IN")}
          </p>

          <p className="mt-1 text-xs text-amber-700">
            Employees per leading skill
          </p>
        </div>
      </div>

      <div className="rounded-xl border border-slate-200 bg-white p-4">
        <h3 className="mb-3 font-semibold text-slate-800">
          Most common employee skills
        </h3>

        <div className="space-y-4">
          {rows.map((row, index) => {
            const count = Number(row.employee_count || 0);
            const percentage =
              highest > 0 ? (count / highest) * 100 : 0;

            return (
              <div key={index}>
                <div className="mb-1 flex items-center justify-between gap-3">
                  <div className="flex min-w-0 items-center gap-2">
                    <span className="w-6 text-xs font-semibold text-indigo-600">
                      #{index + 1}
                    </span>

                    <span className="truncate text-sm font-medium text-slate-800">
                      {String(row.skill_name)}
                    </span>
                  </div>

                  <span className="shrink-0 text-sm font-semibold text-slate-700">
                    {count.toLocaleString("en-IN")}
                  </span>
                </div>

                <div className="ml-8 h-2.5 overflow-hidden rounded-full bg-slate-100">
                  <div
                    className="h-full rounded-full bg-indigo-500 transition-all"
                    style={{ width: `${percentage}%` }}
                  />
                </div>
              </div>
            );
          })}
        </div>

        <p className="mt-4 text-xs text-slate-500">
          Bars show relative adoption compared with the most common skill.
          Employees may have multiple skills.
        </p>
      </div>

      <div className="rounded-xl border border-indigo-100 bg-indigo-50 p-4">
        <div className="flex items-center gap-2 text-indigo-800">
          <Users size={18} />
          <p className="text-sm font-semibold">
            Skill adoption insight
          </p>
        </div>

        <p className="mt-2 text-sm text-indigo-900">
          {topSkills.map((row) => String(row.skill_name)).join(", ")}
          {" "}are tied for the highest adoption, with{" "}
          {highest.toLocaleString("en-IN")} employees each.
        </p>

        {lowest < highest && (
          <p className="mt-2 text-xs text-indigo-700">
            The lowest adoption in this result is{" "}
            {lowest.toLocaleString("en-IN")} employees.
          </p>
        )}

        {rows.length < 10 && (
          <p className="mt-2 text-xs text-indigo-700">
            Only {rows.length} distinct skills are currently available
            in the database.
          </p>
        )}
      </div>
    </div>
  );
}

function AssistantResult({ message }: { message: Message }) {
  const [showSql, setShowSql] = useState(false);

  const data = message.data;

  if (!data) return null;

  const rows = data.rows || [];

  const isDepartmentCount =
    message.mode === "sql" &&
    rows.length > 0 &&
    rows.every(
      (row) =>
        "department_name" in row &&
        "employee_count" in row
    );

  const isProjectCount =
    message.mode === "sql" &&
    rows.length > 0 &&
    rows.every(
      (row) =>
        "project_name" in row &&
        "employee_count" in row
    );

  const isSkillCount =
    message.mode === "sql" &&
    rows.length > 0 &&
    rows.every(
      (row) =>
        "skill_name" in row &&
        "employee_count" in row
    );

  const departmentTotal = isDepartmentCount
    ? rows.reduce(
        (total, row) =>
          total + Number(row.employee_count || 0),
        0
      )
    : 0;

  const highestDepartment = isDepartmentCount
    ? Math.max(
        ...rows.map((row) => Number(row.employee_count || 0))
      )
    : 0;

  const leadingDepartments = isDepartmentCount
    ? rows.filter(
        (row) =>
          Number(row.employee_count || 0) === highestDepartment
      )
    : [];

  const departmentShare =
    departmentTotal > 0
      ? ((highestDepartment / departmentTotal) * 100).toFixed(2)
      : "0.00";

  const projectTotal = isProjectCount
    ? rows.reduce(
        (total, row) =>
          total + Number(row.employee_count || 0),
        0
      )
    : 0;

  const projectMax = isProjectCount
    ? Math.max(
        ...rows.map((row) => Number(row.employee_count || 0))
      )
    : 0;

  const leadingProjects = isProjectCount
    ? rows.filter(
        (row) =>
          Number(row.employee_count || 0) === projectMax
      )
    : [];

  const zeroAssignmentProjects = isProjectCount
    ? rows.filter(
        (row) => Number(row.employee_count || 0) === 0
      ).length
    : 0;

  return (
    <div className="mt-3">
      {data.sources?.length ? (
        <details className="mt-3 border-t border-slate-300 pt-3">
          <summary className="mb-2 cursor-pointer text-xs font-semibold text-slate-600">
            View policy sources ({data.sources.length})
          </summary>

          {data.sources.map((source, index) => (
            <p key={index} className="text-xs text-slate-600">
              {source.source_id ? `[${source.source_id}] ` : ""}{source.title} · {source.category}
              {source.filename && <span> · {source.filename}</span>}
              {source.page && <span> · page {source.page}</span>}
              {source.excerpt && <span className="block mb-2">{source.excerpt}</span>}
            </p>
          ))}
        </details>
      ) : null}

      {isDepartmentCount && (
        <div className="mb-4 grid gap-3 sm:grid-cols-2">
          <div className="rounded-xl border border-indigo-100 bg-indigo-50 p-4">
            <p className="text-sm font-medium text-indigo-700">
              Total active employees
            </p>

            <p className="mt-1 text-3xl font-bold text-indigo-900">
              {departmentTotal.toLocaleString("en-IN")}
            </p>

            <p className="mt-1 text-xs text-indigo-600">
              Across {rows.length} departments
            </p>
          </div>

          <div className="rounded-xl border border-amber-200 bg-amber-50 p-4">
            <div className="flex items-center gap-2 text-amber-700">
              <Trophy size={17} />

              <p className="text-sm font-semibold">
                Highest headcount department
              </p>
            </div>

            {leadingDepartments.map((department, index) => (
              <p
                key={index}
                className="mt-2 text-xl font-bold text-amber-900"
              >
                {String(department.department_name)}
              </p>
            ))}

            <p className="mt-1 text-sm text-amber-800">
              {highestDepartment.toLocaleString("en-IN")} employees
            </p>

            <p className="mt-1 text-xs text-amber-700">
              {departmentShare}% of total workforce
            </p>
          </div>
        </div>
      )}

      {isProjectCount && (
        <div className="mb-4 grid gap-3 sm:grid-cols-2">
          <div className="rounded-xl border border-indigo-100 bg-indigo-50 p-4">
            <p className="text-sm font-medium text-indigo-700">
              Total employee-project assignments
            </p>

            <p className="mt-1 text-3xl font-bold text-indigo-900">
              {projectTotal.toLocaleString("en-IN")}
            </p>

            <p className="mt-1 text-xs text-indigo-600">
              Across {rows.length} projects
            </p>
          </div>

          <div className="rounded-xl border border-amber-200 bg-amber-50 p-4">
            <div className="flex items-center gap-2 text-amber-700">
              <Trophy size={17} />

              <p className="text-sm font-semibold">
                Highest project assignments
              </p>
            </div>

            {leadingProjects.map((project, index) => (
              <p
                key={index}
                className="mt-2 font-semibold text-amber-900"
              >
                {String(project.project_name)}
              </p>
            ))}

            <p className="mt-1 text-sm text-amber-800">
              {projectMax.toLocaleString("en-IN")} assignments each
            </p>

            {zeroAssignmentProjects > 0 && (
              <p className="mt-1 text-xs text-amber-700">
                {zeroAssignmentProjects} projects have no assignments
              </p>
            )}
          </div>
        </div>
      )}

      {isSkillCount && <SkillRanking rows={rows} />}

      {rows.length > 0 && (
        <>
          {message.mode === "sql" && (
            <h3 className="mb-2 font-semibold text-slate-800">
              {isDepartmentCount
                ? "Employee count by department"
                : isProjectCount
                  ? "Employee assignments by project"
                  : isSkillCount
                    ? "Top skills ranking"
                    : "Query results"}
            </h3>
          )}

          {!isSkillCount && (
            <ResultsTable
              rows={rows}
              hideIds={isDepartmentCount || isProjectCount}
            />
          )}

          <p className="mt-2 text-xs text-slate-500">
            {rows.length} record(s) returned
          </p>
        </>
      )}

      {data.sql && (
        <div className="mt-4 border-t border-slate-300 pt-3">
          <button
            type="button"
            onClick={() => setShowSql(!showSql)}
            className="flex items-center gap-2 text-xs font-semibold text-slate-600 hover:text-indigo-700"
          >
            <Database size={14} />

            {showSql
              ? "Hide Admin SQL Debug"
              : "View Admin SQL Debug"}
          </button>

          {showSql && (
            <pre className="mt-3 overflow-x-auto rounded-lg bg-slate-900 p-3 text-xs text-green-200">
              {data.sql}
            </pre>
          )}
        </div>
      )}

      {data.status && (
        <p className="mt-3 text-xs font-semibold text-slate-600">
          Status: {data.status}
        </p>
      )}
    </div>
  );
}

export default function AICopilotPage() {
  const [mode, setMode] = useState("policy");
  const [input, setInput] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [uploadStatus, setUploadStatus] = useState("");
  const [role, setRole] = useState("");
  useEffect(() => {
    const cookie = document.cookie.split("; ").find((entry) => entry.startsWith("hrms_role="));
    setRole(cookie?.slice("hrms_role=".length) ?? "");
  }, []);
  const isAdmin = role === "ADMIN";
  const canManage = isAdmin || role === "MANAGER";

  const [messages, setMessages] = useState<Message[]>([
    {
      role: "assistant",
      text: "Hello! I’m your CB Nest AI Copilot. Ask me about HR policies, projects and skills, or request a leave submission or support ticket.",
    },
  ]);

  async function send(text = input) {
    if (!text.trim() || busy) return;

    const token =
      typeof window !== "undefined"
        ? localStorage.getItem("hrms_access_token")
        : null;

    if (!token) {
      setError("Please sign in to CB Nest first.");
      return;
    }

    setMessages((messages) => [
      ...messages,
      { role: "user", text },
    ]);

    setInput("");
    setBusy(true);
    setError("");

    try {
      const response = await fetch(`${API}/api/v1/chat/${mode}`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${token}`,
        },
        body: JSON.stringify({
          role: "user",
          content: text,
        }),
      });

      const payload = await response.json();

      if (!response.ok) {
        throw new Error(
          payload?.detail?.message ||
          payload?.detail ||
          "Request failed"
        );
      }

      const data: ChatResult = payload.data || payload;

      const answer =
        data.answer ||
        data.message ||
        JSON.stringify(data.result || data);

      setMessages((messages) => [
        ...messages,
        {
          role: "assistant",
          text: answer,
          data,
          mode,
        },
      ]);
    } catch (error) {
      setError(
        error instanceof Error
          ? error.message
          : "Unable to reach the AI service."
      );
    } finally {
      setBusy(false);
    }
  }

  async function uploadPolicy(form: HTMLFormElement) {
    const token = localStorage.getItem("hrms_access_token");
    if (!token || busy) return;
    setBusy(true);
    setUploadStatus("");
    try {
      const response = await fetch(`${API}/api/v1/chat/actions/policy-upload`, {
        method: "POST",
        headers: { Authorization: `Bearer ${token}` },
        body: new FormData(form),
      });
      const payload = await response.json();
      setUploadStatus(payload.data?.message || "The policy could not be uploaded.");
      if (payload.data?.status === "SUCCESS") form.reset();
    } catch {
      setUploadStatus("Unable to reach the policy upload service.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <main className="mx-auto max-w-5xl space-y-6 p-6">
      <header className="flex items-center gap-3">
        <div className="rounded-2xl bg-indigo-100 p-3 text-indigo-700">
          <Bot size={28} />
        </div>

        <div>
          <h1 className="text-2xl font-semibold text-slate-900">
            PeopleOps AI Copilot
          </h1>

          <p className="text-sm text-slate-500">
            Policy answers, HR intelligence and task automation
          </p>
        </div>
      </header>

      <div className="flex flex-wrap gap-2">
        {[
          { id: "policy", label: "Ask HR Policy" },
          { id: "sql", label: "People & Projects" },
          { id: "actions", label: "Automate HR Task" },
        ].map((item) => (
          <button
            key={item.id}
            onClick={() => setMode(item.id)}
            className={`rounded-xl px-4 py-2 text-sm font-medium ${
              mode === item.id
                ? "bg-indigo-600 text-white"
                : "border bg-white text-slate-700"
            }`}
          >
            {item.label}
          </button>
        ))}
      </div>

      <section className="flex min-h-[430px] flex-col rounded-2xl border bg-white shadow-sm">
        <div className="flex items-center gap-2 border-b px-5 py-3 text-sm text-slate-600">
          <Sparkles size={16} className="text-indigo-600" />

          {mode === "policy"
            ? "Policy RAG Assistant"
            : mode === "sql"
              ? "HR Intelligence Assistant"
              : "HR Task Automation"}

          <span className="ml-auto flex items-center gap-1 text-xs">
            <ShieldCheck size={14} />
            Authenticated access
          </span>
        </div>

        <div className="flex-1 space-y-4 overflow-y-auto p-5">
          {messages.map((message, index) => (
            <div
              key={index}
              className={`max-w-[90%] rounded-2xl p-4 text-sm ${
                message.role === "user"
                  ? "ml-auto bg-indigo-600 text-white"
                  : "bg-slate-100 text-slate-800"
              }`}
            >
              <p className="whitespace-pre-wrap">
                {message.text}
              </p>

              {message.role === "assistant" && (
                <AssistantResult message={message} />
              )}
            </div>
          ))}

          {busy && (
            <div className="text-sm text-slate-500">
              Copilot is thinking...
            </div>
          )}
        </div>

        {error && (
          <p className="px-5 text-sm text-red-600">
            {error}
          </p>
        )}

        <form
          className="flex gap-2 border-t p-4"
          onSubmit={(event) => {
            event.preventDefault();
            void send();
          }}
        >
          {mode === "actions" ? (
            <textarea
              aria-label="HR action command"
              value={input}
              onChange={(event) => setInput(event.target.value)}
              placeholder="e.g. Apply SICK leave from 2027-01-04 to 2027-01-04 because unwell confirm"
              rows={2}
              className="min-w-0 flex-1 rounded-xl border px-4 py-3 text-sm outline-none focus:border-indigo-500"
            />
          ) : <input
            aria-label="Copilot question"
            value={input}
            onChange={(event) => setInput(event.target.value)}
            placeholder={
              mode === "policy"
                ? "Ask about leave, WFH, attendance policy…"
                : mode === "sql"
                  ? "Ask about employees, projects or skills…"
                  : "e.g. Apply SICK leave from 2026-12-20 to 2026-12-21"
            }
            className="min-w-0 flex-1 rounded-xl border px-4 py-3 text-sm outline-none focus:border-indigo-500"
          />}

          <button
            disabled={busy || !input.trim()}
            className="rounded-xl bg-indigo-600 px-4 text-white disabled:opacity-50"
          >
            <Send size={18} />
          </button>
        </form>
      </section>

      {mode === "actions" && (
        <details className="rounded-xl border bg-white p-4 text-sm text-slate-700">
          <summary className="cursor-pointer font-medium">HR action commands</summary>
          <p className="mt-2">Review your command before adding <code>confirm</code> and sending it.</p>
          <ul className="mt-2 space-y-2">
            <li><code>create ticket: VPN unavailable confirm</code></li>
            {canManage && <>
              <li><code>approve leave request 12 confirm</code></li>
              <li><code>assign ticket 12 to employee 3 confirm</code></li>
              <li><code>update ticket 12 status: RESOLVED confirm</code></li>
              <li><code>assign employee 3 to project 4 role: Engineer confirm</code></li>
              <li><code className="whitespace-pre-line">{"create announcement title: Example\nbody: Announcement details\nconfirm"}</code></li>
            </>}
            {isAdmin && <>
              <li><code className="whitespace-pre-line">{"create project name: Example\ndescription: Project details\nconfirm"}</code></li>
              <li><code>deactivate employee 3 confirm</code> or <code>reactivate employee 3 confirm</code></li>
            </>}
          </ul>
        </details>
      )}
      {mode === "actions" && isAdmin && (
        <details className="rounded-xl border bg-white p-4 text-sm text-slate-700">
          <summary className="cursor-pointer font-medium">Upload a policy (administrators)</summary>
          <form className="mt-3 grid gap-3" onSubmit={(event) => {
            event.preventDefault();
            void uploadPolicy(event.currentTarget);
          }}>
            <label>Title <input name="title" required minLength={3} maxLength={220} className="rounded border p-1" /></label>
            <label>Category <input name="category" required minLength={2} maxLength={60} className="rounded border p-1" /></label>
            <label>Policy file <input name="file" type="file" required accept=".pdf,.md,.txt" /></label>
            <label className="flex gap-2"><input name="confirmed" type="checkbox" value="true" required /> I confirm this policy should be uploaded.</label>
            <button disabled={busy} className="w-fit rounded bg-indigo-600 px-3 py-2 text-white disabled:opacity-50">Upload policy</button>
          </form>
          <p className="mt-2" role="status">{uploadStatus}</p>
        </details>
      )}

      <p className="text-xs text-slate-500">
        AI actions are submitted through existing HRMS APIs.
        Policy answers are grounded in uploaded policy content;
        data access is controlled by your account role.
      </p>
    </main>
  );
}
