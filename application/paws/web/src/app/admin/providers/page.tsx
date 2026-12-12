"use client";
import Link from "next/link";
import { useState } from "react";
import { AdminPage } from "@/components/AdminPage";
import { PagedControls } from "@/components/PagedControls";
import { usePaged } from "@/lib/hooks";
import { METHOD_LABEL } from "@/lib/format";
const ST: [string, string][] = [["PENDING", "Waiting"], ["VERIFIED", "Verified"], ["REJECTED", "Rejected"], ["all", "All"]];
function List() {
  const [status, setStatus] = useState("PENDING"); const [q, setQ] = useState(""); const [term, setTerm] = useState(""); const p = usePaged<any>("/admin/providers/", { status, q: term });
  return (<><h1>Kitchens</h1><p className="muted">Check the FSSAI licence number against the official record before verifying. The app does not check it for you.</p>
    <div className="chips" role="group" aria-label="Status">{ST.map(([v, l]) => <button key={v} className="chip" aria-pressed={status === v} onClick={() => setStatus(v)}>{l}</button>)}</div>
    <form className="row" style={{ marginTop: 10 }} onSubmit={(e) => { e.preventDefault(); setTerm(q.trim()); }}><input className="input" aria-label="Search kitchens" placeholder="Search name or licence" value={q} onChange={(e) => setQ(e.target.value)} /><button className="btn small">Search</button></form>
    <ul className="list grid">{p.rows.map((k) => <li key={k.id}><Link href={`/admin/providers/${k.id}`} className="card" style={{ textDecoration: "none" }}>
      <div className="row"><h3>{k.name}</h3><span className={`badge ${k.status === "VERIFIED" ? "ok" : k.status === "REJECTED" ? "bad" : "wait"}`}>{k.status.toLowerCase()}</span></div>
      <span className="muted">FSSAI {k.fssai_license} · {k.methods.map((m: string) => METHOD_LABEL[m] ?? m).join(", ")} · {k.listings} listings</span>{k.pending_changes && <span className="badge wait">Change to review</span>}</Link></li>)}</ul>
    <PagedControls shown={p.rows.length} total={p.total} loading={p.loading} hasMore={p.hasMore} more={p.more} error={p.error} empty="No kitchens match." /></>);
}
export default function Page() { return <AdminPage adminOnly>{() => <List />}</AdminPage>; }
