"use client";
import Link from "next/link";
import { use, useState } from "react";
import { AdminPage } from "@/components/AdminPage";
import { History } from "@/components/History";
import { call } from "@/lib/client";
import { useGet } from "@/lib/hooks";
import { METHOD_LABEL, SUITABILITY, when } from "@/lib/format";
function Detail({ id }: { id: string }) {
  const { data: p, loading, reload } = useGet<any>(`/admin/providers/${id}/`); const [notes, setNotes] = useState(""); const [err, setErr] = useState("");
  async function decide(decision: string) { setErr(""); const r = await call<any>(`/admin/providers/${id}/decision/`, "POST", { decision, notes }); if (r.ok) { setNotes(""); reload(); } else setErr(r.data?.message ?? "Something went wrong."); }
  if (loading) return <p>Loading…</p>; if (!p) return <p>We couldn’t find that kitchen.</p>;
  return (<><p><Link href="/admin/providers">← All kitchens</Link></p><h1>{p.name}</h1><p><span className={`badge ${p.status === "VERIFIED" ? "ok" : p.status === "REJECTED" ? "bad" : "wait"}`}>{p.status.toLowerCase()}</span></p>
    <div className="cols"><div className="card"><h3>Details</h3><dl className="kv"><dt>FSSAI licence</dt><dd>{p.fssai_license}</dd><dt>Phone</dt><dd>{p.contact_phone || "—"}</dd><dt>Email</dt><dd>{p.contact_email || "—"}</dd><dt>Address</dt><dd>{p.address || "—"}</dd><dt>Fulfilment</dt><dd>{p.methods.map((m: string) => METHOD_LABEL[m] ?? m).join(", ")}</dd><dt>Serves</dt><dd>{p.areas.length ? p.areas.join(", ") : "Everywhere"}</dd></dl>{p.business_details && <p>{p.business_details}</p>}</div>
      <div className="card"><h3>People</h3>{p.members.map((m: any) => <span key={m.username}>{m.username} <span className="muted">({m.role})</span></span>)}<h3 style={{ marginTop: 8 }}>Business photo</h3>{p.photos.profile?.live ? <img src={p.photos.profile.live.src} alt={`${p.name} photo`} width={120} height={120} style={{ borderRadius: 12, objectFit: "cover" }} loading="lazy" /> : <span className="muted">No live photo.</span>}
        {p.photos.profile?.status === "PENDING" && <span className="badge wait">A new photo is waiting. <Link href="/admin/media">Review it</Link></span>}</div></div>
    <h2>Recent food</h2><ul className="list" style={{ gap: 6 }}>{p.recent_listings.map((l: any) => <li key={l.id}><Link href={`/admin/food/${l.id}`}>{l.name}</Link> <span className={`badge ${(SUITABILITY[l.status] ?? { cls: "wait" }).cls}`}>{(SUITABILITY[l.status] ?? { label: l.status }).label}</span></li>)}</ul>
    <h2>Decision</h2><div className="card">{err && <p className="err" role="alert">{err}</p>}<label className="field">Notes (required to reject)<textarea className="input" maxLength={500} value={notes} onChange={(e) => setNotes(e.target.value)} /></label>
      <div className="row" style={{ justifyContent: "flex-start", flexWrap: "wrap" }}>{p.status !== "VERIFIED" && <button className="btn small" onClick={() => decide("VERIFIED")}>Verify</button>}{p.status !== "REJECTED" && <button className="btn small ghost" onClick={() => decide("REJECTED")}>{p.status === "VERIFIED" ? "Revoke verification" : "Reject"}</button>}</div></div>
    {p.verifications.length > 0 && <><h2>Earlier decisions</h2><ul className="list" style={{ gap: 6 }}>{p.verifications.map((v: any, i: number) => <li key={i} className="muted">{when(v.at)} · {v.decision.toLowerCase()} by {v.by}{v.notes ? ` · ${v.notes}` : ""}</li>)}</ul></>}
    {p.change_requests.length > 0 && <><h2>Profile change requests</h2><ul className="list">{p.change_requests.map((c: any) => <li key={c.id} className="card"><span className={`badge ${c.status === "APPROVED" ? "ok" : c.status === "REJECTED" ? "bad" : "wait"}`}>{c.status.toLowerCase()}</span>
      <dl className="kv">{Object.entries(c.changes).map(([k, v]) => <><dt key={`a${k}`}>{k}</dt><dd key={`b${k}`}>{String(c.previous[k] ?? "")} → {String(v)}</dd></>)}</dl>{c.status === "PENDING" && <Link href="/admin/change-requests">Review it</Link>}{c.notes && <span className="muted">{c.notes}</span>}</li>)}</ul></>}
    <History target={`provider:${id}`} /></>);
}
export default function Page({ params }: { params: Promise<{ id: string }> }) { const { id } = use(params); return <AdminPage adminOnly>{() => <Detail id={id} />}</AdminPage>; }
