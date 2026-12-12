"use client";
import { useEffect, useState } from "react";
import { PortalPage } from "@/components/PortalPage";
import { call, upload } from "@/lib/client";

// Real shelter JSON from /shelter/mine/ and /shelter/<slug>/profile/ (api/shelters/portal.py: portal_json):
//   pending_change { changes, previous, at } · last_decision { status, notes, at } · photos { cover: {live, status, note, pending}, profile: … }
// Verified details (name, locality, district, address, phone) go to a change request; the rest saves at once.
function Form() {
  const [list, setList] = useState<any[]>([]); const [i, setI] = useState(0); const [msg, setMsg] = useState(""); const [err, setErr] = useState(""); const [busy, setBusy] = useState(false);
  useEffect(() => { call("/shelter/mine/").then((r) => r.ok && setList(r.data)); }, []);
  const s = list[i]; if (!s) return <p>Loading…</p>;
  const put = (n: any) => setList(list.map((x, k) => (k === i ? n : x)));
  async function save(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault(); setBusy(true); setErr(""); setMsg(""); const f = new FormData(e.currentTarget); const dc = String(f.get("dog_count") ?? "").trim();
    const body: any = { current_need: f.get("current_need"), receiving_hours: f.get("receiving_hours"), description: f.get("description"), dog_count: dc === "" ? null : Number(dc), contact_email: f.get("contact_email"), delivery_instructions: f.get("delivery_instructions") };
    for (const k of ["name", "locality", "district", "private_address", "private_phone"]) { const v = String(f.get(k) ?? "").trim(); if (v) body[k] = v; }
    const r = await call<any>(`/shelter/${s.slug}/profile/`, "PATCH", body); setBusy(false);
    if (r.ok) { put(r.data); setMsg(r.data?.note === "sent for review" ? "Saved. The verified details you changed were sent to SecondBowl for review." : "Saved."); } else setErr(r.data?.message ?? "Something went wrong."); }
  async function withdraw() { setErr(""); const r = await call<any>(`/shelter/${s.slug}/profile/`, "DELETE"); if (r.ok) { put(r.data); setMsg("Change request withdrawn."); } else setErr(r.data?.message ?? "Something went wrong."); }
  async function photo(e: React.ChangeEvent<HTMLInputElement>) { const file = e.target.files?.[0]; if (!file) return; setErr(""); setMsg(""); const fd = new FormData(); fd.append("photo", file); fd.append("kind", "cover"); const r = await upload<any>(`/shelter/${s.slug}/photo/`, fd); if (r.ok) { put(r.data); setMsg("Photo updated. It appears publicly once a moderator approves it."); } else setErr(r.data?.message ?? "Upload failed."); }
  return (<><h1>Shelter profile and needs</h1>
    {list.length > 1 && <div className="chips" role="group" aria-label="Choose shelter">{list.map((x, k) => <button key={x.slug} className="chip" aria-pressed={k === i} onClick={() => setI(k)}>{x.name}</button>)}</div>}
    <p><span className={`badge ${s.verification_status === "VERIFIED" ? "ok" : "wait"}`}>{s.verification_status === "VERIFIED" ? "Verified" : s.verification_status === "PENDING" ? "Waiting for verification" : "Not verified"}</span></p>
    {s.pending_change && <div className="note" role="status">A change to your verified details is waiting for review: {Object.keys(s.pending_change.changes).join(", ")}. The current details stay live until it is approved. <button className="btn small ghost" onClick={withdraw}>Withdraw the request</button></div>}
    {s.last_decision && <p className={s.last_decision.status === "REJECTED" ? "err" : "muted"}>Last review of your changes: {s.last_decision.status === "APPROVED" ? "approved" : "not approved"}{s.last_decision.notes ? ` — ${s.last_decision.notes}` : ""}{s.last_decision.at ? ` (${new Date(s.last_decision.at).toLocaleDateString("en-IN")})` : ""}</p>}
    <div className="card"><h3>Cover photo</h3>{s.photos?.cover?.live?.src ? <img src={s.photos.cover.live.src} alt={`Current photo of ${s.name}`} width={560} height={264} style={{ width: "100%", height: "auto", borderRadius: 16 }} /> : <p className="muted">No photo yet. Supporters see a placeholder.</p>}
      {s.photos?.cover?.status === "PENDING" && s.photos?.cover?.pending && <><p className="muted">New photo waiting for a moderator:</p><img src={s.photos.cover.pending.thumb} alt="New photo, waiting for review" width={280} height={158} style={{ width: 280, height: "auto", borderRadius: 16 }} /></>}
      {s.photos?.cover?.status === "REJECTED" && <p className="err">Your photo was not approved{s.photos.cover.note ? `: ${s.photos.cover.note}` : ""}. Please choose another one.</p>}
      {s.photos?.cover?.status === "REMOVED" && <p className="err">Your photo was removed by SecondBowl{s.photos.cover.note ? `: ${s.photos.cover.note}` : ""}.</p>}
      <label className="btn ghost small" style={{ cursor: "pointer", justifySelf: "start" }}>Choose a photo<input type="file" accept="image/jpeg,image/png,image/webp" onChange={photo} style={{ position: "absolute", left: -999 }} /></label><span className="muted">Visible to everyone once your shelter is verified. Location data is removed from photos.</span></div>
    <form key={s.slug + JSON.stringify(s.pending_change?.changes ?? {})} onSubmit={save} className="stack" style={{ marginTop: 14 }}>
      <label className="field">Shelter name{s.verification_status === "VERIFIED" ? " (verified: changes go to review)" : ""}<input className="input" name="name" defaultValue={s.name} maxLength={120} required /></label>
      <label className="field">Locality (verified: changes go to review)<input className="input" name="locality" defaultValue={s.locality} maxLength={80} required /></label>
      <label className="field">District (verified: changes go to review)<input className="input" name="district" defaultValue={s.district} maxLength={60} required /></label>
      <label className="field">What does the shelter need right now?<input className="input" name="current_need" defaultValue={s.current_need} maxLength={200} /></label>
      <label className="field">When can food be received?<input className="input" name="receiving_hours" defaultValue={s.receiving_hours} maxLength={120} /></label>
      <label className="field">Number of dogs<input className="input" name="dog_count" type="number" min={0} defaultValue={s.dog_count ?? ""} /></label>
      <label className="field">About the shelter<textarea className="input" name="description" defaultValue={s.description} maxLength={600} rows={4} style={{ padding: 12 }} /></label>
      <label className="field">Contact email (private)<input className="input" name="contact_email" type="email" defaultValue={s.contact_email} maxLength={120} /></label>
      <label className="field">Delivery instructions (private; only the kitchen and our team see them)<textarea className="input" name="delivery_instructions" defaultValue={s.delivery_instructions} maxLength={500} rows={2} style={{ padding: 12 }} /></label>
      <label className="field">Address (private; verified: changes go to review)<textarea className="input" name="private_address" defaultValue={s.private_address} maxLength={400} rows={2} style={{ padding: 12 }} required /></label>
      <label className="field">Phone (private; verified: changes go to review)<input className="input" name="private_phone" defaultValue={s.private_phone} maxLength={30} required /></label>
      {err && <p className="err" role="alert">{err}</p>}{msg && <p className="note" role="status">{msg}</p>}<button className="btn" disabled={busy}>{busy ? "Saving…" : "Save changes"}</button></form></>);
}
export default function Requirements() { return <PortalPage kind="shelter">{() => <Form />}</PortalPage>; }
