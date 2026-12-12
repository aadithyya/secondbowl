"use client";
import Link from "next/link";
import { use, useState } from "react";
import { AdminPage } from "@/components/AdminPage";
import { History } from "@/components/History";
import { call, uploadWithProgress } from "@/lib/client";
import { useGet } from "@/lib/hooks";
import { ACTION_KINDS } from "@/lib/disputes";
import { DISPUTE_STATUS, STATUS_LABEL, inr, when } from "@/lib/format";
function Detail({ id, isAdmin }: { id: string; isAdmin: boolean }) {
  const { data: d, loading, setData } = useGet<any>(`/admin/disputes/${id}/`); const staff = useGet<any[]>("/admin/staff/");
  const [err, setErr] = useState(""); const [note, setNote] = useState(""); const [reply, setReply] = useState(""); const [pct, setPct] = useState<number | null>(null); const [assignee, setAssignee] = useState(""); const [stNote, setStNote] = useState("");
  const [outcome, setOutcome] = useState("REFUND"); const [reason, setReason] = useState(""); const [kind, setKind] = useState("REFUND_STARTED"); const [anotes, setAnotes] = useState(""); const [amount, setAmount] = useState("");
  async function run(path: string, body: any, then?: () => void) { setErr(""); const r = await call<any>(`/admin/disputes/${id}/${path}/`, "POST", body); if (r.ok) { setData(r.data); then?.(); } else setErr(r.data?.message ?? "Something went wrong."); }
  async function send(e: React.FormEvent<HTMLFormElement>) { e.preventDefault(); setErr(""); const f = new FormData(e.currentTarget); const files = (f.getAll("photos") as File[]).filter((x) => x.size > 0);
    if (files.length > 3 || files.some((x) => x.size > 5 * 1024 * 1024)) return setErr("Attach up to 3 photos, each under 5 MB."); f.set("body", reply); setPct(0);
    const r = await uploadWithProgress<any>(`/disputes/${id}/messages/`, f, setPct); setPct(null); if (r.ok) { setData(r.data); setReply(""); (e.target as HTMLFormElement).reset(); } else setErr(r.data?.message ?? "Something went wrong."); }
  if (loading) return <p>Loading…</p>; if (!d) return <p>We couldn’t find that dispute.</p>; const closed = d.status === "RESOLVED";
  return (<><p><Link href="/admin/disputes">← All disputes</Link></p><h1>{d.category_label}</h1>
    <p><span className={`badge ${closed ? "ok" : "wait"}`}>{DISPUTE_STATUS[d.status] ?? d.status}</span> <span className="muted">Order <Link href={`/admin/orders/${d.order}`}>{d.order}</Link> · {STATUS_LABEL[d.order_status] ?? d.order_status} · {d.shelter} · supporter {d.supporter} · opened by {d.opened_by_role} {when(d.opened_at)}</span></p>
    {err && <p className="err" role="alert">{err}</p>}
    {!closed && <div className="card stack"><h3>Handling</h3><p className="muted">Assigned to: <strong>{d.assigned_to ?? "nobody yet"}</strong></p>
      <div className="row" style={{ flexWrap: "wrap" }}><select className="input" style={{ flex: 1 }} aria-label="Assign to" value={assignee} onChange={(e) => setAssignee(e.target.value)}><option value="">Choose a staff member</option>{(staff.data ?? []).map((u) => <option key={u.id} value={u.id}>{u.username}</option>)}</select>
        <button className="btn small" disabled={!assignee} onClick={() => run("assign", { user_id: Number(assignee) })}>Assign</button><button className="btn small ghost" onClick={() => run("assign", { user_id: "me" })}>Take it myself</button></div>
      <label className="field">Note with a status change (shown in the history)<input className="input" maxLength={200} value={stNote} onChange={(e) => setStNote(e.target.value)} /></label>
      <div className="row" style={{ justifyContent: "flex-start", flexWrap: "wrap" }}>{["OPEN", "IN_REVIEW", "WAITING"].filter((s) => s !== d.status).map((s) => <button key={s} className="btn small ghost" onClick={() => run("status", { status: s, note: stNote }, () => setStNote(""))}>{s === "WAITING" ? "Wait for a reply from them" : s === "IN_REVIEW" ? "Mark in review" : "Reopen as new"}</button>)}</div></div>}
    <h2>Conversation <span className="muted" style={{ fontSize: "var(--fs-meta)" }}>(the people involved can see this)</span></h2>
    <ul className="list">{d.messages.map((m: any) => <li key={m.id} className="card" style={m.mine ? { background: "var(--surface-alt)" } : undefined}><div className="row"><strong>{m.role}{m.author ? ` · ${m.author}` : ""}</strong><span className="muted">{when(m.at)}</span></div><span style={{ whiteSpace: "pre-wrap" }}>{m.body}</span>
      {m.files.length > 0 && <div className="photos">{m.files.map((f: any, i: number) => <a key={i} href={f.url} target="_blank" rel="noreferrer"><img src={f.thumb} alt="Photo attached to this message" loading="lazy" /></a>)}</div>}</li>)}</ul>
    <form onSubmit={send} className="stack"><label className="field">Reply to everyone involved<textarea className="input" required maxLength={2000} value={reply} onChange={(e) => setReply(e.target.value)} /></label>
      <label className="field">Photos (optional)<input className="input" name="photos" type="file" accept="image/jpeg,image/png,image/webp" multiple style={{ padding: 12, height: "auto" }} /></label>
      {pct !== null && <div role="progressbar" aria-valuenow={pct} aria-label="Upload progress" style={{ height: 8, background: "var(--border)", borderRadius: 4 }}><div style={{ width: `${pct}%`, height: 8, background: "var(--accent)", borderRadius: 4 }} /></div>}
      <button className="btn small" disabled={pct !== null || !reply.trim()}>{pct !== null ? "Sending…" : "Send reply"}</button></form>
    <h2>Internal notes <span className="muted" style={{ fontSize: "var(--fs-meta)" }}>(staff only, never shown to supporters, shelters or kitchens)</span></h2>
    <ul className="list">{d.internal_notes.map((n: any) => <li key={n.id} className="card" style={{ background: "#FFF8E1", borderStyle: "dashed" }}><div className="row"><strong>{n.author}</strong><span className="muted">{when(n.at)}</span></div><span style={{ whiteSpace: "pre-wrap" }}>{n.body}</span></li>)}</ul>
    <div className="card stack"><label className="field">Add an internal note<textarea className="input" maxLength={2000} value={note} onChange={(e) => setNote(e.target.value)} /></label><button className="btn small ghost" disabled={!note.trim()} onClick={() => run("notes", { body: note }, () => setNote(""))}>Save note</button></div>
    {closed ? <div className="card"><h3>Resolved</h3><span>{d.resolution === "REFUND" ? "Refund" : "Closed without refund"}: {d.resolution_reason}</span>{d.actions.map((a: any, i: number) => <span key={i} className="muted">{a.label}{a.amount_paise != null ? ` · ${inr(a.amount_paise)}` : ""}{a.notes ? ` · ${a.notes}` : ""}</span>)}</div>
      : <><h2>Resolve</h2><div className="card stack"><p className="muted">Resolving closes the report and tells everyone involved. Operations staff and admins can resolve disputes.</p>
        <label className="field">Outcome<select className="input" value={outcome} onChange={(e) => { setOutcome(e.target.value); setKind(e.target.value === "REFUND" ? "REFUND_STARTED" : "NO_ACTION"); }}><option value="REFUND">Refund the supporter</option><option value="COMPLETE">Close without a refund</option></select></label>
        <label className="field">Reason for the decision (the people involved will see it)<textarea className="input" maxLength={500} value={reason} onChange={(e) => setReason(e.target.value)} /></label>
        <label className="field">Action taken<select className="input" value={kind} onChange={(e) => setKind(e.target.value)}>{Object.entries(ACTION_KINDS).map(([v, l]) => <option key={v} value={v}>{l}</option>)}</select></label>
        <label className="field">Details of the action (optional)<input className="input" maxLength={500} value={anotes} onChange={(e) => setAnotes(e.target.value)} /></label>
        {outcome === "REFUND" && <label className="field">Refund amount in ₹ (optional, up to the order total)<input className="input" type="number" min="0" step="0.5" value={amount} onChange={(e) => setAmount(e.target.value)} /></label>}
        <button className="btn" disabled={!reason.trim()} onClick={() => run("resolve", { outcome, reason, action_kind: kind, action_notes: anotes, ...(outcome === "REFUND" && amount !== "" ? { amount_paise: Math.round(Number(amount) * 100) } : {}) })}>Resolve dispute</button>
        {isAdmin && <span className="muted">After a refund is agreed, mark it paid on the order page once the money has gone back.</span>}</div></>}
    <h2>Status history</h2><ol className="list" style={{ gap: 6 }}>{d.history.map((e: any, i: number) => <li key={i} className="muted">{when(e.at)} · {e.kind}{e.to ? ` → ${DISPUTE_STATUS[e.to] ?? e.to}` : ""} · {e.actor}{e.note ? ` · ${e.note}` : ""}</li>)}</ol>
    <History target={`dispute:${id}`} /></>);
}
export default function Page({ params }: { params: Promise<{ id: string }> }) { const { id } = use(params); return <AdminPage>{({ isAdmin }) => <Detail id={id} isAdmin={isAdmin} />}</AdminPage>; }
