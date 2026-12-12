"use client";
import Link from "next/link";
import { use, useState } from "react";
import { AdminPage } from "@/components/AdminPage";
import { History } from "@/components/History";
import { call } from "@/lib/client";
import { useGet } from "@/lib/hooks";
import { when } from "@/lib/format";
const Photo = ({ label, v }: { label: string; v: any }) => <div className="card"><h3>{label}</h3>{v?.live ? <img src={v.live.src} srcSet={v.live.srcset} sizes="280px" width={280} height={140} alt={label} style={{ width: "100%", height: "auto", borderRadius: 12 }} loading="lazy" /> : <span className="muted">No live photo.</span>}
  {v?.status === "PENDING" && <span className="badge wait">A new photo is waiting. <Link href="/admin/media">Review it</Link></span>}{v?.status === "REJECTED" && <span className="muted">Last upload rejected: {v.note}</span>}</div>;
function Detail({ slug }: { slug: string }) {
  const { data: s, loading, reload } = useGet<any>(`/admin/shelters/${slug}/`); const [notes, setNotes] = useState(""); const [err, setErr] = useState("");
  async function decide(decision: string) { setErr(""); const r = await call<any>(`/admin/shelters/${slug}/decision/`, "POST", { decision, notes }); if (r.ok) { setNotes(""); reload(); } else setErr(r.data?.message ?? "Something went wrong."); }
  if (loading) return <p>Loading…</p>; if (!s) return <p>We couldn’t find that shelter.</p>;
  return (<><p><Link href="/admin/shelters">← All shelters</Link></p><h1>{s.name}</h1>
    <p><span className={`badge ${s.status === "VERIFIED" ? "ok" : s.status === "REJECTED" ? "bad" : "wait"}`}>{s.status.toLowerCase()}</span> {s.demo && <span className="badge wait">Demo shelter</span>} <span className="muted">{s.locality}, {s.district}</span></p>
    <div className="cols"><div className="card"><h3>Details (private)</h3><dl className="kv"><dt>Address</dt><dd>{s.private_address}</dd><dt>Phone</dt><dd>{s.private_phone}</dd><dt>Email</dt><dd>{s.contact_email || "—"}</dd><dt>Delivery notes</dt><dd>{s.delivery_instructions || "—"}</dd><dt>Dogs</dt><dd>{s.dog_count ?? "—"}</dd><dt>Receives food</dt><dd>{s.receiving_hours || "—"}</dd><dt>Needs</dt><dd>{s.current_need || "—"}</dd><dt>Orders</dt><dd><Link href={`/admin/orders?shelter=${s.slug}`}>{s.orders}</Link></dd></dl>{s.description && <p>{s.description}</p>}</div>
      <div className="card"><h3>Documents</h3>{s.documents.length ? s.documents.map((d: any, i: number) => <a key={i} href={d.url} target="_blank" rel="noreferrer">Document {i + 1} ({d.type}) · {when(d.at)}</a>) : <span className="muted">None.</span>}
        <h3 style={{ marginTop: 8 }}>People</h3>{s.members.map((m: any) => <span key={m.username}>{m.username} <span className="muted">({m.role})</span></span>)}</div></div>
    <div className="cols"><Photo label="Cover photo" v={s.photos.cover} /><Photo label="Profile picture" v={s.photos.profile} /></div>
    <h2>Decision</h2><div className="card">{err && <p className="err" role="alert">{err}</p>}
      <label className="field">Notes for the applicant (required to reject)<textarea className="input" maxLength={500} value={notes} onChange={(e) => setNotes(e.target.value)} /></label>
      <div className="row" style={{ justifyContent: "flex-start", flexWrap: "wrap" }}>{s.status !== "VERIFIED" && <button className="btn small" onClick={() => decide("VERIFIED")}>Verify</button>}{s.status !== "REJECTED" && <button className="btn small ghost" onClick={() => decide("REJECTED")}>{s.status === "VERIFIED" ? "Revoke verification" : "Reject"}</button>}</div></div>
    {s.verifications.length > 0 && <><h2>Earlier decisions</h2><ul className="list" style={{ gap: 6 }}>{s.verifications.map((v: any, i: number) => <li key={i} className="muted">{when(v.at)} · {v.decision.toLowerCase()} by {v.by}{v.notes ? ` · ${v.notes}` : ""}</li>)}</ul></>}
    {s.change_requests.length > 0 && <><h2>Profile change requests</h2><ul className="list">{s.change_requests.map((c: any) => <li key={c.id} className="card"><span className={`badge ${c.status === "APPROVED" ? "ok" : c.status === "REJECTED" ? "bad" : "wait"}`}>{c.status.toLowerCase()}</span>
      <dl className="kv">{Object.entries(c.changes).map(([k, v]) => <><dt key={`a${k}`}>{k}</dt><dd key={`b${k}`}>{String(c.previous[k] ?? "")} → {String(v)}</dd></>)}</dl>{c.status === "PENDING" && <Link href="/admin/change-requests">Review it</Link>}{c.notes && <span className="muted">{c.notes}</span>}</li>)}</ul></>}
    <History target={`shelter:${slug}`} /></>);
}
export default function Page({ params }: { params: Promise<{ slug: string }> }) { const { slug } = use(params); return <AdminPage adminOnly>{() => <Detail slug={slug} />}</AdminPage>; }
