"use client";
import Link from "next/link";
import { Fragment, useState } from "react";
import { AdminPage } from "@/components/AdminPage";
import { PagedControls } from "@/components/PagedControls";
import { call } from "@/lib/client";
import { usePaged } from "@/lib/hooks";
import { when } from "@/lib/format";
const LABEL: Record<string, string> = { name: "Name", locality: "Locality", district: "District", private_address: "Address", private_phone: "Phone", fssai_license: "FSSAI licence" };
function List() {
  const [status, setStatus] = useState("PENDING"); const [type, setType] = useState("all"); const p = usePaged<any>("/admin/change-requests/", { status, type }); const [notes, setNotes] = useState<Record<string, string>>({}); const [err, setErr] = useState("");
  const key = (c: any) => `${c.type}:${c.id}`;
  async function decide(c: any, decision: "APPROVED" | "REJECTED") { setErr(""); const r = await call<any>(`/admin/change-requests/${c.type}/${c.id}/decision/`, "POST", { decision, notes: notes[key(c)] ?? "" }); if (r.ok) p.reload(); else setErr(r.data?.message ?? "Something went wrong."); }
  return (<><h1>Profile changes</h1><p className="muted">A verified shelter or kitchen asked to change a detail that was checked when it was verified. The old value stays live until you approve.</p>
    <div className="chips" role="group" aria-label="Status">{[["PENDING", "Waiting"], ["APPROVED", "Approved"], ["REJECTED", "Rejected"], ["all", "All"]].map(([v, l]) => <button key={v} className="chip" aria-pressed={status === v} onClick={() => setStatus(v)}>{l}</button>)}</div>
    <div className="chips" role="group" aria-label="Type" style={{ marginTop: 8 }}>{[["all", "Shelters and kitchens"], ["shelter", "Shelters"], ["provider", "Kitchens"]].map(([v, l]) => <button key={v} className="chip" aria-pressed={type === v} onClick={() => setType(v)}>{l}</button>)}</div>
    {err && <p className="err" role="alert" style={{ marginTop: 10 }}>{err}</p>}
    <ul className="list grid">{p.rows.map((c) => <li key={key(c)} className="card stack">
      <div className="row"><h3><Link href={c.type === "shelter" ? `/admin/shelters/${c.subject_ref}` : `/admin/providers/${c.subject_ref}`}>{c.subject}</Link></h3><span className={`badge ${c.status === "APPROVED" ? "ok" : c.status === "REJECTED" ? "bad" : "wait"}`}>{c.status.toLowerCase()}</span></div>
      <span className="muted">{c.type === "shelter" ? "Shelter" : "Kitchen"} · asked by {c.requested_by} · {when(c.at)}</span>
      <dl className="kv">{Object.entries(c.changes).map(([k, v]) => <Fragment key={k}><dt>{LABEL[k] ?? k}</dt><dd>{String(c.previous[k] ?? "")} → <strong>{String(v)}</strong></dd></Fragment>)}</dl>
      {c.status === "PENDING" ? <><label className="field">Notes for them (required to reject)<textarea className="input" maxLength={500} value={notes[key(c)] ?? ""} onChange={(e) => setNotes({ ...notes, [key(c)]: e.target.value })} /></label>
        <div className="row" style={{ justifyContent: "flex-start", flexWrap: "wrap" }}><button className="btn small" onClick={() => decide(c, "APPROVED")}>Approve the change</button><button className="btn small ghost" onClick={() => decide(c, "REJECTED")}>Reject</button></div></> : c.notes && <span>Notes: {c.notes}</span>}</li>)}</ul>
    <PagedControls shown={p.rows.length} total={p.total} loading={p.loading} hasMore={p.hasMore} more={p.more} error={p.error} empty="No change requests." /></>);
}
export default function Page() { return <AdminPage adminOnly>{() => <List />}</AdminPage>; }
