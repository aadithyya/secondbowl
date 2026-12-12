"use client";
import Link from "next/link";
import { useState } from "react";
import { AdminPage } from "@/components/AdminPage";
import { PagedControls } from "@/components/PagedControls";
import { usePaged } from "@/lib/hooks";
import { DISPUTE_CATEGORIES } from "@/lib/disputes";
import { DISPUTE_STATUS, STATUS_LABEL, when } from "@/lib/format";
function List() {
  const [status, setStatus] = useState("open"); const [category, setCategory] = useState(""); const [assigned, setAssigned] = useState(typeof window !== "undefined" ? new URLSearchParams(location.search).get("assigned") ?? "" : ""); const [q, setQ] = useState(""); const [term, setTerm] = useState("");
  const p = usePaged<any>("/admin/disputes/", { status, category, assigned, q: term });
  return (<><h1>Disputes</h1>
    <div className="chips" role="group" aria-label="Status">{[["open", "Open"], ["OPEN", "New"], ["IN_REVIEW", "In review"], ["WAITING", "Waiting for a reply"], ["closed", "Resolved"], ["all", "All"]].map(([v, l]) => <button key={v} className="chip" aria-pressed={status === v} onClick={() => setStatus(v)}>{l}</button>)}</div>
    <form className="cols three" style={{ marginTop: 10 }} onSubmit={(e) => { e.preventDefault(); setTerm(q.trim()); }}>
      <label className="field">What went wrong<select className="input" value={category} onChange={(e) => setCategory(e.target.value)}><option value="">All kinds</option>{Object.entries(DISPUTE_CATEGORIES).map(([v, l]) => <option key={v} value={v}>{l}</option>)}</select></label>
      <label className="field">Assigned to<select className="input" value={assigned} onChange={(e) => setAssigned(e.target.value)}><option value="">Anyone</option><option value="me">Me</option><option value="none">Nobody yet</option></select></label>
      <label className="field">Search order, shelter or supporter<span style={{ display: "flex", gap: 8 }}><input className="input" value={q} onChange={(e) => setQ(e.target.value)} /><button className="btn small">Search</button></span></label></form>
    <ul className="list grid">{p.rows.map((d) => <li key={d.id}><Link href={`/admin/disputes/${d.id}`} className="card" style={{ textDecoration: "none" }}>
      <div className="row"><h3>{d.category_label}</h3><span className={`badge ${d.status === "RESOLVED" ? "ok" : "wait"}`}>{DISPUTE_STATUS[d.status] ?? d.status}</span></div>
      <span>Order {d.order} · {STATUS_LABEL[d.order_status] ?? d.order_status}</span><span className="muted">{d.shelter} · supporter {d.supporter} · opened by {d.opened_by_role} · {d.message_count} message(s)</span>
      <span className="muted">{d.assigned_to ? `Assigned to ${d.assigned_to}` : "Nobody has picked this up"} · updated {when(d.updated_at)}</span></Link></li>)}</ul>
    <PagedControls shown={p.rows.length} total={p.total} loading={p.loading} hasMore={p.hasMore} more={p.more} error={p.error} empty="No disputes match." /></>);
}
export default function Page() { return <AdminPage>{() => <List />}</AdminPage>; }
