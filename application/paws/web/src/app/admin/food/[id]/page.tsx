"use client";
import Link from "next/link";
import { use, useState } from "react";
import { AdminPage } from "@/components/AdminPage";
import { History } from "@/components/History";
import { call } from "@/lib/client";
import { useGet } from "@/lib/hooks";
import { inr, SUITABILITY, when } from "@/lib/format";
const CHECK: [string, string][] = [["ingredients", "I reviewed every ingredient against the signed-off criteria"], ["preparation", "I reviewed how the food was prepared"], ["seasoning", "I reviewed the salt, spices, oil and sauces"],
  ["storage_expiry", "I reviewed the storage and how long it stays good"], ["cross_contamination", "I reviewed the cross-contamination notes"]];
const DEC: [string, string][] = [["APPROVED", "Approve for dogs"], ["REJECTED", "Reject"], ["NEEDS_INFO", "Ask the kitchen for more information"], ["SUSPENDED", "Suspend"], ["UNAVAILABLE", "Mark unavailable"]];
function Detail({ id, isAdmin }: { id: string; isAdmin: boolean }) {
  const { data: l, loading, reload } = useGet<any>(`/admin/food/${id}/`); const [dec, setDec] = useState("APPROVED"); const [guid, setGuid] = useState(""); const [notes, setNotes] = useState(""); const [chk, setChk] = useState<Record<string, boolean>>({}); const [err, setErr] = useState(""); const [busy, setBusy] = useState(false);
  async function submit() { setErr(""); setBusy(true); const r = await call<any>(`/admin/food/${id}/review/`, "POST", { decision: dec, guidance_reference: guid, notes, checklist: chk }); setBusy(false); if (r.ok) { setNotes(""); setGuid(""); setChk({}); reload(); } else setErr(r.data?.message ?? "Something went wrong."); }
  if (loading) return <p>Loading…</p>; if (!l) return <p>We couldn’t find that listing.</p>;
  const st = SUITABILITY[l.status] ?? { label: l.status, cls: "wait", help: "" }; const demo = l.status === "DEMO_ONLY"; const c = l.criteria;
  return (<><p><Link href="/admin/food">← All food</Link></p><h1>{l.name}</h1>
    <div className="row" style={{ justifyContent: "flex-start", flexWrap: "wrap" }}><span className={`badge ${st.cls}`}>{st.label}</span>{demo && <span className="badge wait">Demo data</span>}{l.paused && <span className="badge wait">Paused by the kitchen</span>}
      {l.approval.current && <span className={`badge ${l.approval.valid ? "ok" : "wait"}`}>{l.approval.provisional ? "Provisional approval" : l.approval.valid ? "Valid approval" : "Approval out of date"}</span>}</div>
    <p className="muted">{st.help}</p>
    <div className={l.orderable ? "note" : "err"} role="status"><strong>{l.orderable ? "Supporters can order this." : "Supporters can’t order this."}</strong> {l.ordering_reason}</div>
    {!c.signed_off && <p className="note"><strong>The food-safety criteria are not signed off.</strong> Any approval you give now is recorded as provisional and will not make this food orderable. <Link href="/admin/food">See sign-off</Link></p>}
    <div className="cols"><div className="card"><h3>What the kitchen told us</h3><dl className="kv"><dt>Kitchen</dt><dd><Link href={`/admin/providers/${l.provider_id}`}>{l.provider}</Link> ({l.provider_status.toLowerCase()})</dd><dt>Price</dt><dd>{inr(l.price_paise)}</dd><dt>Quantity</dt><dd>{l.quantity_label}</dd><dt>Type</dt><dd>{l.category || "—"}</dd>
      <dt>Ingredients</dt><dd>{l.ingredients || "Not given"}</dd><dt>Preparation</dt><dd>{l.preparation || "Not given"}</dd><dt>Salt and seasoning</dt><dd>{l.seasoning || "Not given"}</dd><dt>Best used within</dt><dd>{l.shelf_life_hours ? `${l.shelf_life_hours} hours` : "Not given"}</dd><dt>Storage</dt><dd>{l.storage_info || "Not given"}</dd><dt>Kitchen notes</dt><dd>{l.cross_contamination || "Not given"}</dd></dl></div>
      <div className="card"><h3>Photo</h3>{l.photos?.live ? <img src={l.photos.live.src} srcSet={l.photos.live.srcset} sizes="280px" width={280} height={200} alt={l.name} style={{ width: "100%", height: "auto", borderRadius: 12 }} loading="lazy" /> : <span className="muted">No live photo.</span>}{l.photos?.status === "PENDING" && <span className="badge wait">A new photo is waiting. <Link href="/admin/media">Review it</Link></span>}</div></div>
    {l.risk_flags.length > 0 && <p className="note" role="note"><strong>Look closely at:</strong> {l.risk_flags.join(", ")}. This is only a prompt from a short word list. It is incomplete and is never a decision. A written reason is required to approve.</p>}
    {l.missing_info.length > 0 && <p className="err" role="alert">Safety information missing: {l.missing_info.join(", ")}. This listing can’t be approved until the kitchen provides it.</p>}
    <h2>Review</h2>
    {demo ? <p className="note">Demo food can never be approved or sold.</p> : !isAdmin ? <p className="note">Only administrators can record a decision. Operations staff can read everything on this page.</p> : <div className="card stack">
      <label className="field">Decision<select className="input" value={dec} onChange={(e) => setDec(e.target.value)}>{DEC.map(([v, t]) => <option key={v} value={v}>{t}</option>)}</select></label>
      <fieldset style={{ border: 0, padding: 0 }} className="stack"><legend><strong>Review checklist</strong> <span className="muted">(all five are required to approve)</span></legend>{CHECK.map(([k, t]) => <label key={k} className="radio"><input type="checkbox" checked={!!chk[k]} onChange={(e) => setChk({ ...chk, [k]: e.target.checked })} />{t}</label>)}</fieldset>
      <label className="field">Guidance or reference relied on {dec === "APPROVED" ? "(required)" : "(optional)"}<input className="input" value={guid} onChange={(e) => setGuid(e.target.value)} placeholder="For example: guideline name and section, or the adviser consulted" /></label>
      <label className="field">Notes for the kitchen {dec === "APPROVED" ? (l.risk_flags.length ? "(required: some ingredients were flagged)" : "(optional)") : "(required: say why)"}<textarea className="input" maxLength={1000} value={notes} onChange={(e) => setNotes(e.target.value)} /></label>
      {err && <p className="err" role="alert">{err}</p>}<button className="btn" disabled={busy} onClick={submit}>{busy ? "Saving…" : "Save decision"}</button></div>}
    <h2>Review history</h2>{!l.reviews.length ? <p className="muted">No reviews yet.</p> : <ul className="list">{l.reviews.map((r: any, i: number) => <li key={i} className="card"><div className="row"><strong>{(SUITABILITY[r.decision] ?? { label: r.decision }).label}</strong><span className="muted">{when(r.at)}</span></div>
      <span className="muted">by {r.by} · criteria {r.criteria_version || "none"}{r.provisional ? " · provisional" : ""}</span>{r.guidance && <span>Guidance: {r.guidance}</span>}{r.notes && <span>{r.notes}</span>}
      <span className="muted">Checklist: {Object.entries(r.checklist ?? {}).filter(([, v]) => v).map(([k]) => k.replace("_", " ")).join(", ") || "none ticked"}</span></li>)}</ul>}
    <History target={`listing:${id}`} /></>);
}
export default function Page({ params }: { params: Promise<{ id: string }> }) { const { id } = use(params); return <AdminPage>{({ isAdmin }) => <Detail id={id} isAdmin={isAdmin} />}</AdminPage>; }
