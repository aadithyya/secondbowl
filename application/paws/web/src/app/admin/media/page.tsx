"use client";
import { useState } from "react";
import { AdminPage } from "@/components/AdminPage";
import { History } from "@/components/History";
import { PagedControls } from "@/components/PagedControls";
import { call } from "@/lib/client";
import { usePaged } from "@/lib/hooks";
import { when } from "@/lib/format";
const KIND: Record<string, string> = { SHELTER_COVER: "Shelter cover photo", SHELTER_PROFILE: "Shelter profile picture", FOOD_PHOTO: "Food photo", PROVIDER_PROFILE: "Kitchen photo" };
const ST: [string, string][] = [["PENDING", "Waiting for review"], ["APPROVED", "Live"], ["REJECTED", "Rejected"], ["REMOVED", "Removed"]];
function List() {
  const [status, setStatus] = useState("PENDING"); const [kind, setKind] = useState(""); const [q, setQ] = useState(""); const [term, setTerm] = useState("");
  const p = usePaged<any>("/admin/media/", { status, kind, q: term }); const [notes, setNotes] = useState<Record<string, string>>({}); const [err, setErr] = useState("");
  async function act(id: string, action: "approve" | "reject" | "remove") { setErr(""); const r = await call<any>(`/admin/media/${id}/${action}/`, "POST", { note: notes[id] ?? "" });
    if (r.ok) { p.setRows(p.rows.filter((x) => x.id !== id)); p.reload(); } else setErr(r.data?.message ?? "Something went wrong."); }
  return (<><h1>Photos</h1><p className="muted">Shelter, food and kitchen photos are held privately until you approve them. Feeding-update photos and dispute attachments are private evidence: they never appear here and have no public address.</p>
    <div className="chips" role="group" aria-label="Status">{ST.map(([v, l]) => <button key={v} className="chip" aria-pressed={status === v} onClick={() => setStatus(v)}>{l}</button>)}</div>
    <form className="cols" style={{ marginTop: 10 }} onSubmit={(e) => { e.preventDefault(); setTerm(q.trim()); }}>
      <label className="field">What kind<select className="input" value={kind} onChange={(e) => setKind(e.target.value)}><option value="">All kinds</option>{Object.entries(KIND).map(([v, l]) => <option key={v} value={v}>{l}</option>)}</select></label>
      <label className="field">Search shelter, food, kitchen or uploader<span style={{ display: "flex", gap: 8 }}><input className="input" value={q} onChange={(e) => setQ(e.target.value)} /><button className="btn small">Search</button></span></label></form>
    {err && <p className="err" role="alert">{err}</p>}
    <ul className="list grid">{p.rows.map((a) => <li key={a.id} className="card stack">
      <div style={{ width: "100%", aspectRatio: "4 / 3", background: "var(--surface-alt)", borderRadius: 14, overflow: "hidden", display: "grid", placeItems: "center" }}>{a.thumb ? <img src={a.thumb} alt={`${KIND[a.kind]} for ${a.owner}`} loading="lazy" style={{ width: "100%", height: "100%", objectFit: "cover" }} /> : <span className="muted">Image deleted</span>}</div>
      <div className="row"><h3>{a.owner}</h3><span className={`badge ${a.status === "APPROVED" ? "ok" : a.status === "PENDING" ? "wait" : "bad"}`}>{({ PENDING: "Waiting", APPROVED: "Live", REJECTED: "Rejected", REMOVED: "Removed" } as any)[a.status]}</span></div>
      <span className="muted">{KIND[a.kind]} · uploaded by {a.uploader ?? "unknown"} · {when(a.at)}{a.moderated_by ? ` · reviewed by ${a.moderated_by}` : ""}</span>{a.note && <span>Reason: {a.note}</span>}
      {(a.status === "PENDING" || a.status === "APPROVED") && <><label className="field">{a.status === "PENDING" ? "Reason (required to reject)" : "Reason for removing"}<input className="input" maxLength={300} value={notes[a.id] ?? ""} onChange={(e) => setNotes({ ...notes, [a.id]: e.target.value })} /></label>
        <div className="row" style={{ justifyContent: "flex-start", flexWrap: "wrap" }}>{a.status === "PENDING" && <><button className="btn small" onClick={() => act(a.id, "approve")}>Approve and publish</button><button className="btn small ghost" onClick={() => act(a.id, "reject")}>Reject</button></>}
          {a.status === "APPROVED" && <button className="btn small ghost" onClick={() => act(a.id, "remove")}>Remove from public view</button>}</div></>}
      <History target={`asset:${a.id}`} /></li>)}</ul>
    <PagedControls shown={p.rows.length} total={p.total} loading={p.loading} hasMore={p.hasMore} more={p.more} error={p.error} empty="No photos in this list." /></>);
}
export default function Page() { return <AdminPage>{() => <List />}</AdminPage>; }
