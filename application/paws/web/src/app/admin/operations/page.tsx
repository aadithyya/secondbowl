"use client";
import { useState } from "react";
import { AdminPage } from "@/components/AdminPage";
import { PagedControls } from "@/components/PagedControls";
import { call } from "@/lib/client";
import { useGet, usePaged } from "@/lib/hooks";
import { CATEGORIES as NOTE_CATEGORIES } from "@/lib/notifications";

// Everything staff need day to day that is not a queue of its own: background jobs,
// failed notification emails, and pending account-deletion requests.
// All three endpoints are admin-only; the server enforces it the same way.
function Jobs() {
  // GET /admin/jobs/ answers a plain array of { name, every_seconds, last_run, status, detail, overdue } (not paged).
  const { data, loading, status: error, reload } = useGet<any[]>("/admin/jobs/");
  const [busy, setBusy] = useState<string | null>(null); const [msg, setMsg] = useState("");
  if (loading) return <p>Loading…</p>;
  if (error) return <p className="err" role="alert">The job status could not be loaded.</p>;
  return (<><ul className="list grid">{(data ?? []).map((j) => <li key={j.name} className="card">
    <div className="row"><h3>{j.name}</h3><span className={`badge ${j.status === "ok" ? "ok" : j.status === "error" ? "bad" : "wait"}`}>{j.status === "never" ? "Never run" : j.status}</span>{j.overdue && <span className="badge bad">Overdue: is the worker running?</span>}</div>
    <span className="muted">Runs every {j.every_seconds < 60 ? `${j.every_seconds} seconds` : `${Math.round(j.every_seconds / 60)} minutes`}. Last: {j.last_run ? new Date(j.last_run).toLocaleString("en-IN") : "not yet"}</span>
    {j.detail && <span className="muted">{j.detail}</span>}
    <div className="row" style={{ justifyContent: "flex-start" }}><button className="btn small ghost" disabled={busy === j.name} onClick={async () => { setBusy(j.name); setMsg(""); const r = await call<any>(`/admin/jobs/${j.name}/run/`, "POST"); setBusy(null); if (r.ok) { setMsg(`Ran ${j.name}: ${r.data?.detail ?? "done"}`); reload(); } else setMsg(r.data?.message ?? "Could not run the job."); }}>Run now</button>{busy === j.name && <span className="muted">Running…</span>}</div>
  </li>)}</ul>{msg && <p className="note" role="status">{msg}</p>}</>);
}
function Deliveries() {
  const [status, setStatus] = useState("FAILED");
  // GET /admin/notification-deliveries/?status= answers the paged envelope.
  const { rows, total, loading, error, hasMore, more } = usePaged<any>("/admin/notification-deliveries/", { status });
  const [busy, setBusy] = useState<number | null>(null); const [msg, setMsg] = useState("");
  return (<><div className="chips" role="group" aria-label="Choose delivery status">{["FAILED", "PENDING", "SENT"].map((s) => <button key={s} className="chip" aria-pressed={status === s} onClick={() => setStatus(s)}>{s === "FAILED" ? "Failed" : s === "PENDING" ? "Waiting to send" : "Sent"}</button>)}</div>
    {!loading && !rows.length ? <p className="muted">No {status === "FAILED" ? "failed" : status === "PENDING" ? "queued" : "sent"} emails.</p> : <ul className="list grid">{rows.map((d: any) => <li key={d.id} className="card">
      <div className="row"><h3>{d.subject}</h3><span className={`badge ${d.status === "SENT" ? "ok" : d.status === "FAILED" ? "bad" : "wait"}`}>{d.status}</span></div>
      <span className="muted">To {d.user} · {NOTE_CATEGORIES[d.category] ?? d.category} · {new Date(d.at).toLocaleString("en-IN")} · {d.attempts} attempt(s)</span>
      {d.status === "PENDING" && <span className="muted">For in-app notifications the link is {d.link}</span>}
      {d.last_error && <span className="err" style={{ overflowWrap: "anywhere" }}>{d.last_error}</span>}
      {d.status !== "SENT" && <div><button className="btn small ghost" disabled={busy === d.id} onClick={async () => { setBusy(d.id); setMsg(""); const r = await call<any>(`/admin/notification-deliveries/${d.id}/retry/`, "POST"); setBusy(null); if (r.ok) setMsg("Queued again. The email worker sends it."); else setMsg(r.data?.message ?? "Could not queue it again."); }}>Queue again</button></div>}
    </li>)}</ul>}
    <PagedControls shown={rows.length} total={total} loading={loading} hasMore={hasMore} more={more} error={error} empty={`No ${status.toLowerCase()} emails.`} />{msg && <p className="note" role="status">{msg}</p>}</>);
}
function Deletions() {
  // GET /admin/deletion-requests/ answers a plain list of pending requests (not paged).
  const { data, loading, status: error, reload } = useGet<any[]>("/admin/deletion-requests/");
  const [err, setErr] = useState(""); const [busy, setBusy] = useState<number | null>(null);
  if (loading) return <p>Loading…</p>;
  if (error) return <p className="err" role="alert">Deletion requests could not be loaded.</p>;
  if (!data?.length) return <p className="muted">No pending account-deletion requests.</p>;
  return (<ul className="list grid">{data.map((d) => <li key={d.id} className="card"><h3>{d.username}</h3>
    <span className="muted">Asked on {new Date(d.at).toLocaleString("en-IN")}{d.note ? ` · ${d.note}` : ""}</span>
    {err && <p className="err" role="alert">{err}</p>}
    <button className="btn small" disabled={busy === d.id} onClick={async () => { setBusy(d.id); setErr(""); const r = await call<any>(`/admin/deletion-requests/${d.id}/process/`, "POST"); setBusy(null); if (r.ok) reload(); else setErr(r.data?.message ?? "Something went wrong."); }}>Anonymise account</button></li>)}</ul>);
}
export default function Page() {
  return <AdminPage adminOnly>{() => (<><h1>Operations</h1>
    <h2>Background jobs</h2><p className="muted">The worker container runs these on a schedule. "Overdue" means the worker has not run that job for longer than usual: check that the worker is up.</p><Jobs />
    <h2>Email notifications</h2><p className="muted">Every email the platform tried to send. A failed one shows why; queue it again once the problem is fixed.</p><Deliveries />
    <h2>Account deletion requests</h2><p className="muted">Processing removes the person's name, email, saved shelters and notifications. Their orders stay for financial records.</p><Deletions /></>)}</AdminPage>;
}
