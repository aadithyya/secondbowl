"use client";
import { useState } from "react";
import { AdminPage } from "@/components/AdminPage";
import { PagedControls } from "@/components/PagedControls";
import { usePaged } from "@/lib/hooks";
function View() {
  // /admin/audit/ answers the standard paged envelope { results, total, offset, limit, next_offset }.
  const [action, setAction] = useState(""); const [applied, setApplied] = useState("");
  const { rows, total, loading, error, hasMore, more } = usePaged<any>("/admin/audit/", { action: applied });
  return (<><h1>Audit log</h1><p className="muted">Newest first. Entries cannot be edited or deleted through the app.</p>
    <form className="row" onSubmit={(e) => { e.preventDefault(); setApplied(action.trim()); }}><input className="input" placeholder="Filter by action (for example food.review)" value={action} onChange={(e) => setAction(e.target.value)} aria-label="Filter by action" /><button className="btn small">Filter</button></form>
    {!loading && !rows.length ? <p className="muted">Nothing recorded yet.</p> : <ul className="list">{rows.map((a, i) => <li key={i} className="card"><div className="row"><strong>{a.action}</strong><span className="muted">{new Date(a.at).toLocaleString("en-IN")}</span></div><span className="muted">{a.actor} → {a.target}</span>{a.detail && Object.keys(a.detail ?? {}).length > 0 && <code style={{ overflowWrap: "anywhere" }}>{JSON.stringify(a.detail)}</code>}</li>)}</ul>}
    <PagedControls shown={rows.length} total={total} loading={loading} hasMore={hasMore} more={more} error={error} empty="Nothing recorded yet." /></>);
}
export default function Page() { return <AdminPage adminOnly>{() => <View />}</AdminPage>; }
