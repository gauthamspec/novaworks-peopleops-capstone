"use client";
import { useState } from "react";
import { Bot, Send, Sparkles, ShieldCheck } from "lucide-react";

type ChatResult = { answer?: string; sources?: Array<{title:string;category:string;filename?:string|null}>; sql?: string|null; rows?: Array<Record<string,unknown>>; status?:string; message?:string; result?:unknown };
type Message = { role:"user"|"assistant"; text:string; data?:ChatResult; mode?:string };
const API = process.env.NEXT_PUBLIC_API_BASE_URL || "http://localhost:8000";

export default function AICopilotPage() {
  const [mode,setMode] = useState("policy");
  const [input,setInput] = useState("");
  const [busy,setBusy] = useState(false);
  const [error,setError] = useState("");
  const [messages,setMessages] = useState<Message[]>([{role:"assistant",text:"Hello! I’m your CB Nest AI Copilot. Ask me about HR policies, projects and skills, or request a leave submission or support ticket."}]);
  async function send(text=input) {
    if (!text.trim() || busy) return;
    const token = typeof window !== "undefined" ? localStorage.getItem("hrms_access_token") : null;
    if (!token) { setError("Please sign in to CB Nest first."); return; }
    setMessages(m=>[...m,{role:"user",text}]); setInput(""); setBusy(true); setError("");
    try {
      const response = await fetch(`${API}/api/v1/chat/${mode}`,{method:"POST",headers:{"Content-Type":"application/json",Authorization:`Bearer ${token}`},body:JSON.stringify({role:"user",content:text})});
      const payload = await response.json();
      if (!response.ok) throw new Error(payload?.detail?.message || payload?.detail || "Request failed");
      const data:ChatResult = payload.data || payload;
      const answer = data.answer || data.message || JSON.stringify(data.result || data);
      setMessages(m=>[...m,{role:"assistant",text:answer,data,mode}]);
    } catch(e) { setError(e instanceof Error ? e.message : "Unable to reach the AI service."); }
    finally { setBusy(false); }
  }
  return <main className="mx-auto max-w-5xl space-y-6 p-6">
    <header className="flex items-center gap-3"><div className="rounded-2xl bg-indigo-100 p-3 text-indigo-700"><Bot size={28}/></div><div><h1 className="text-2xl font-semibold text-slate-900">PeopleOps AI Copilot</h1><p className="text-sm text-slate-500">Policy answers, HR intelligence and task automation</p></div></header>
    <div className="flex flex-wrap gap-2">{[{id:"policy",label:"Ask HR Policy"},{id:"sql",label:"People & Projects"},{id:"actions",label:"Automate HR Task"}].map(x=><button key={x.id} onClick={()=>setMode(x.id)} className={`rounded-xl px-4 py-2 text-sm font-medium ${mode===x.id?"bg-indigo-600 text-white":"border bg-white text-slate-700"}`}>{x.label}</button>)}</div>
    <section className="flex min-h-[430px] flex-col rounded-2xl border bg-white shadow-sm">
      <div className="flex items-center gap-2 border-b px-5 py-3 text-sm text-slate-600"><Sparkles size={16} className="text-indigo-600"/> {mode==="policy"?"Policy RAG Assistant":mode==="sql"?"HR Intelligence Assistant":"HR Task Automation"}<span className="ml-auto flex items-center gap-1 text-xs"><ShieldCheck size={14}/> Authenticated access</span></div>
      <div className="flex-1 space-y-4 overflow-y-auto p-5">{messages.map((m,i)=><div key={i} className={`max-w-[90%] rounded-2xl p-4 text-sm ${m.role==="user"?"ml-auto bg-indigo-600 text-white":"bg-slate-100 text-slate-800"}`}><p className="whitespace-pre-wrap">{m.text}</p>{m.data?.sources?.length ? <div className="mt-3 border-t border-slate-300 pt-2"><p className="mb-1 text-xs font-semibold">Sources</p>{m.data.sources.map((s,j)=><p key={j} className="text-xs">{s.title} · {s.category}{s.filename?` · ${s.filename}`:""}</p>)}</div>:null}{m.data?.sql?<pre className="mt-3 overflow-x-auto rounded-lg bg-slate-900 p-3 text-xs text-green-200">{m.data.sql}</pre>:null}{m.data?.rows?.length?<div className="mt-3 overflow-x-auto"><table className="min-w-full text-xs"><tbody>{m.data.rows.slice(0,20).map((r,j)=><tr key={j} className="border-t border-slate-300">{Object.entries(r).map(([k,v])=><td key={k} className="px-2 py-1"><b>{k}:</b> {String(v)}</td>)}</tr>)}</tbody></table></div>:null}{m.data?.status?<p className="mt-2 text-xs font-semibold">Status: {m.data.status}</p>:null}</div>)}</div>
      {error?<p className="px-5 text-sm text-red-600">{error}</p>:null}
      <form className="flex gap-2 border-t p-4" onSubmit={e=>{e.preventDefault();void send();}}><input value={input} onChange={e=>setInput(e.target.value)} placeholder={mode==="policy"?"Ask about leave, WFH, attendance policy…":mode==="sql"?"Ask about projects, Python or FastAPI skills…":"e.g. Apply SICK leave from 2026-12-20 to 2026-12-21 because of fever"} className="min-w-0 flex-1 rounded-xl border px-4 py-3 text-sm outline-none focus:border-indigo-500"/><button disabled={busy||!input.trim()} className="rounded-xl bg-indigo-600 px-4 text-white disabled:opacity-50"><Send size={18}/></button></form>
    </section>
    <p className="text-xs text-slate-500">AI actions are submitted through existing HRMS APIs. Policy answers are grounded in uploaded policy content; data access is controlled by your account role.</p>
  </main>;
}
