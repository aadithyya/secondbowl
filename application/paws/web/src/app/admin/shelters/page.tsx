"use client";
import Link from "next/link";
import { useState } from "react";
import { AdminPage } from "@/components/AdminPage";
import { PagedControls } from "@/components/PagedControls";
import { usePaged } from "@/lib/hooks";
const ST: [string, string][] = [["PENDING", "Waiting"], ["VERIFIED", "Verified"], ["REJECTED", "Rejected"], ["all", "All"]];
function List() {
  const [status, setStatus] = useState("PENDING"); const [q, setQ] = useState(""); const [term, setTerm] = useState(""); const [demo, setDemo] = useState("");
  const p = usePaged<any>("/admin/shelters/", { status, q: term, demo });
  return (<><h1>Shelters</h1>
    <div className="chips" role="group" aria-label="Status">{ST.map(([v, l]) => <button key={v} className="chip" aria-pressed={status === v} onClick={() => setStatus(v)}>{l}</button>)}</div>
    <form className="cols" onSubmit={(e) => { e.preventDefault(); setTerm(q.trim()); }} style={{ marginTop: 10 }}>
      <label className="field">Search name, place or slug<span style={{ display: "flex", gap: 8 }}><input className="input" value={q} onChange={(e) => setQ(e.target.value)} /><button className="btn small">Search</button></span></label>
      <label className="field">Demo data<select className="input" value={demo} onChange={(e) => setDemo(e.target.value)}><option value="">Show all</option><option value="0">Real only</option><option value="1">Demo only</option></select></label></form>
    <ul className="list grid">{p.rows.map((s) => <li key={s.slug}><Link href={`/admin/shelters/${s.slug}`} className="card" style={{ textDecoration: "none" }}>
      <div className="row"><h3>{s.name}</h3><span className={`badge ${s.status === "VERIFIED" ? "ok" : s.status === "REJECTED" ? "bad" : "wait"}`}>{s.status.toLowerCase()}</span></div>
      <span className="muted">{s.locality}, {s.district}{s.dog_count != null ? ` · ${s.dog_count} dogs` : ""} · {s.members} {s.members === 1 ? "person" : "people"}</span>
      <div className="row" style={{ justifyContent: "flex-start", flexWrap: "wrap" }}>{s.demo && <span className="badge wait">Demo</span>}{s.pending_changes && <span className="badge wait">Change to review</span>}{s.photos_pending > 0 && <span className="badge wait">{s.photos_pending} photo(s) to review</span>}</div></Link></li>)}</ul>
    <PagedControls shown={p.rows.length} total={p.total} loading={p.loading} hasMore={p.hasMore} more={p.more} error={p.error} empty="No shelters match." /></>);
}
export default function Page() { return <AdminPage adminOnly>{() => <List />}</AdminPage>; }
