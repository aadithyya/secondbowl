"use client";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { Suspense, useState } from "react";
import { AdminPage } from "@/components/AdminPage";
import { PagedControls } from "@/components/PagedControls";
import { usePaged } from "@/lib/hooks";
import { inr, METHOD_LABEL, STATUS_LABEL } from "@/lib/format";
function List() {
  const sp = useSearchParams(); const [status, setStatus] = useState(sp.get("status") ?? ""); const [problem, setProblem] = useState(sp.get("problem") === "1"); const [q, setQ] = useState(""); const [term, setTerm] = useState("");
  const p = usePaged<any>("/admin/orders/", { status, q: term, problem: problem ? "1" : "", shelter: sp.get("shelter") ?? "", provider: sp.get("provider") ?? "" });
  return (<><h1>Orders</h1>
    <form className="cols" onSubmit={(e) => { e.preventDefault(); setTerm(q.trim()); }}>
      <label className="field">Status<select className="input" value={status} onChange={(e) => setStatus(e.target.value)}><option value="">All</option>{Object.entries(STATUS_LABEL).map(([v, l]) => <option key={v} value={v}>{l}</option>)}</select></label>
      <label className="field">Search reference, shelter, kitchen or supporter<span style={{ display: "flex", gap: 8 }}><input className="input" value={q} onChange={(e) => setQ(e.target.value)} /><button className="btn small">Search</button></span></label></form>
    <label className="radio" style={{ marginTop: 8 }}><input type="checkbox" checked={problem} onChange={(e) => setProblem(e.target.checked)} />Only orders where the shelter reported a receipt problem</label>
    <ul className="list grid">{p.rows.map((o) => <li key={o.reference}><Link href={`/admin/orders/${o.reference}`} className="card" style={{ textDecoration: "none" }}>
      <div className="row"><h3>{o.reference}</h3><span className="price">{inr(o.total_paise)}</span></div><span>{STATUS_LABEL[o.status] ?? o.status}</span><span className="muted">{o.shelter} · {o.provider} · {METHOD_LABEL[o.method]} · by {o.supporter}</span></Link></li>)}</ul>
    <PagedControls shown={p.rows.length} total={p.total} loading={p.loading} hasMore={p.hasMore} more={p.more} error={p.error} empty="No orders match." /></>);
}
export default function Page() { return <AdminPage>{() => <Suspense><List /></Suspense>}</AdminPage>; }
