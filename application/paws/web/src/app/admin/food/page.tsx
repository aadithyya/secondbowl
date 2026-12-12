"use client";
import Link from "next/link";
import { useState } from "react";
import { AdminPage } from "@/components/AdminPage";
import { PagedControls } from "@/components/PagedControls";
import { call } from "@/lib/client";
import { useGet, usePaged } from "@/lib/hooks";
import { inr, SUITABILITY, when } from "@/lib/format";
/** The formal sign-off of the review criteria. Until a qualified person has signed them off, nothing can be ordered. Only a superuser can record it. */
function Criteria() {
  const { data, reload } = useGet<any>("/admin/food-criteria/"); const [err, setErr] = useState(""); const [reason, setReason] = useState("");
  if (!data) return null; const s = data.status;
  async function record(e: React.FormEvent<HTMLFormElement>) { e.preventDefault(); setErr(""); const f = new FormData(e.currentTarget);
    const r = await call<any>("/admin/food-criteria/", "POST", Object.fromEntries(["version", "signed_by_name", "qualification", "reference", "notes"].map((k) => [k, f.get(k)]))); r.ok ? reload() : setErr(r.data?.message ?? "Something went wrong."); }
  async function revoke() { setErr(""); const r = await call<any>("/admin/food-criteria/revoke/", "POST", { reason }); if (r.ok) { setReason(""); reload(); } else setErr(r.data?.message ?? "Something went wrong."); }
  return (<div className="card" style={{ marginBottom: 12 }}><h3>Food-safety criteria sign-off</h3>
    {s.signed_off ? <p className="note"><strong>Signed off.</strong> Version {s.version}, by {s.signed_by_name} ({s.qualification}). Reference: {s.reference}. Recorded {when(s.at)}.</p>
      : <p className="err" role="alert"><strong>Not signed off, so food ordering is closed.</strong> Reviewers can still review food, but every approval is provisional and cannot be ordered until the criteria are signed off and the food is reviewed again.</p>}
    <p className="muted">Sign-off means a qualified person, such as a veterinarian or food-safety adviser, has reviewed and approved the criteria reviewers use. It is not something an administrator can grant on their own judgement.</p>
    {err && <p className="err" role="alert">{err}</p>}
    {data.can_change ? <>
      {s.signed_off && <div className="row" style={{ flexWrap: "wrap" }}><input className="input" style={{ flex: 1 }} aria-label="Reason for revoking" placeholder="Why is the sign-off being revoked?" value={reason} onChange={(e) => setReason(e.target.value)} /><button className="btn small ghost" onClick={revoke}>Revoke sign-off</button></div>}
      <details><summary><strong>{s.signed_off ? "Record a new version" : "Record the sign-off"}</strong></summary><form onSubmit={record} className="stack" style={{ marginTop: 8 }}>
        <label className="field">Criteria version<input className="input" name="version" required maxLength={40} placeholder="For example v1-2026-06" /></label><label className="field">Signed off by (full name)<input className="input" name="signed_by_name" required maxLength={120} /></label>
        <label className="field">Their qualification<input className="input" name="qualification" required maxLength={200} placeholder="For example BVSc, registered veterinarian" /></label><label className="field">Where the signed criteria are kept<input className="input" name="reference" required maxLength={200} /></label>
        <label className="field">Notes<input className="input" name="notes" maxLength={500} /></label><p className="note">Recording a new version means food approved under earlier criteria must be reviewed again before it can be ordered.</p><button className="btn small">Record sign-off</button></form></details></>
      : <p className="muted">Only a superuser can record or revoke the sign-off.</p>}
    {data.history.length > 0 && <details><summary><strong>Sign-off history</strong></summary><ul className="list" style={{ gap: 6 }}>{data.history.map((h: any) => <li key={h.id} className="muted">{when(h.at)} · version {h.version} · {h.signed_by_name} · recorded by {h.recorded_by} · {h.status === "active" ? "active" : h.status === "superseded" ? "superseded by a newer version" : `revoked ${when(h.revoked_at)}: ${h.revoked_reason}`}</li>)}</ul></details>}</div>);
}
const ST: [string, string][] = [["PENDING_REVIEW", "Waiting"], ["NEEDS_INFO", "Needs info"], ["APPROVED", "Approved"], ["REJECTED", "Rejected"], ["SUSPENDED", "Suspended"], ["UNAVAILABLE", "Unavailable"], ["DEMO_ONLY", "Demo"], ["all", "All"]];
function List() {
  const [status, setStatus] = useState("PENDING_REVIEW"); const [q, setQ] = useState(""); const [term, setTerm] = useState(""); const p = usePaged<any>("/admin/food/", { status, q: term });
  return (<><h1>Food review</h1><p className="muted">A person decides every listing. No keyword list or software approves food.</p><Criteria />
    <div className="chips" role="group" aria-label="Status">{ST.map(([v, l]) => <button key={v} className="chip" aria-pressed={status === v} onClick={() => setStatus(v)}>{l}</button>)}</div>
    <form className="row" style={{ marginTop: 10 }} onSubmit={(e) => { e.preventDefault(); setTerm(q.trim()); }}><input className="input" aria-label="Search food" placeholder="Search name, kitchen or ingredient" value={q} onChange={(e) => setQ(e.target.value)} /><button className="btn small">Search</button></form>
    <ul className="list grid">{p.rows.map((l) => { const st = SUITABILITY[l.status] ?? { label: l.status, cls: "wait" }; return (<li key={l.id}><Link href={`/admin/food/${l.id}`} className="card" style={{ textDecoration: "none" }}>
      <div className="row"><h3>{l.name}</h3><span className="price">{inr(l.price_paise)}</span></div><span className="muted">{l.provider} · {l.quantity_label}{l.category ? ` · ${l.category}` : ""}</span>
      <div className="row" style={{ justifyContent: "flex-start", flexWrap: "wrap" }}><span className={`badge ${st.cls}`}>{st.label}</span>{l.demo && <span className="badge wait">Demo</span>}<span className={`badge ${l.orderable ? "ok" : "bad"}`}>{l.orderable ? "Can be ordered" : "Can’t be ordered"}</span></div>
      {!l.orderable && <span className="muted">{l.ordering_reason}</span>}{l.missing_info.length > 0 && <span className="muted">Missing: {l.missing_info.join(", ")}</span>}</Link></li>); })}</ul>
    <PagedControls shown={p.rows.length} total={p.total} loading={p.loading} hasMore={p.hasMore} more={p.more} error={p.error} empty="No food matches." /></>);
}
export default function Page() { return <AdminPage>{() => <List />}</AdminPage>; }
