"use client";
import { useState } from "react";
import { PortalPage } from "@/components/PortalPage";
import { call, upload } from "@/lib/client";
import { useGet } from "@/lib/hooks";
import { METHOD_LABEL } from "@/lib/format";

// Real provider JSON from /provider/mine/ and /provider/<id>/profile/ (api/onboarding/views.py: provider_json):
//   pending_change { changes, previous, at }  ·  last_decision { status, notes, at }  ·  photos { profile: {live, status, note, pending} }
// Verified details (name, fssai_license) go to a change request; the rest saves at once.
function Kitchen() {
  const { data, loading, setData } = useGet<any[]>("/provider/mine/"); const [msg, setMsg] = useState(""); const [err, setErr] = useState("");
  async function save(e: React.FormEvent<HTMLFormElement>, id: number) {
    e.preventDefault(); setMsg(""); setErr(""); const f = new FormData(e.currentTarget);
    const body: any = { fulfillment_methods: f.getAll("m"), contact_phone: f.get("contact_phone"), contact_email: f.get("contact_email"), address: f.get("address"), business_details: f.get("business_details") };
    const name = String(f.get("name") ?? "").trim(); if (name) body.name = name;
    const fssai = String(f.get("fssai_license") ?? "").trim(); if (fssai) body.fssai_license = fssai;
    const areas = String(f.get("service_areas") ?? "").split(",").map((x) => x.trim()).filter(Boolean);
    if (areas.length) body.service_areas = areas;
    const r = await call<any>(`/provider/${id}/profile/`, "PATCH", body);
    if (r.ok) { setData((data ?? []).map((p) => (p.id === id ? r.data : p))); setMsg(r.data?.note === "sent for review" ? "Saved. The verified details you changed were sent to SecondBowl for review." : "Saved."); } else setErr(r.data?.message ?? "Something went wrong."); }
  async function withdraw(id: number) { setErr(""); const r = await call<any>(`/provider/${id}/profile/`, "DELETE"); if (r.ok) { setData((data ?? []).map((p) => (p.id === id ? r.data : p))); setMsg("Change request withdrawn."); } else setErr(r.data?.message ?? "Something went wrong."); }
  async function photo(id: number, file?: File) { if (!file) return; setErr(""); setMsg(""); const fd = new FormData(); fd.append("photo", file); const r = await upload<any>(`/provider/${id}/photo/`, fd); if (r.ok) { setData((data ?? []).map((p) => (p.id === id ? r.data : p))); setMsg("Photo updated. It appears once a moderator approves it."); } else setErr(r.data?.message ?? "Upload failed."); }
  if (loading) return <p>Loading…</p>;
  return (<><h1>Kitchen profile</h1>{err && <p className="err" role="alert">{err}</p>}{msg && <p className="note" role="status">{msg}</p>}
    {(data ?? []).map((p) => <div key={p.id} className="stack">
      {p.pending_change && <div className="note" role="status">A change to your verified details is waiting for review: {Object.keys(p.pending_change.changes).join(", ")}. The current details stay live until it is approved. <button className="btn small ghost" onClick={() => withdraw(p.id)}>Withdraw the request</button></div>}
      {p.last_decision && <p className={`muted${p.last_decision.status === "REJECTED" ? " err" : ""}`}>Last review of your changes: {p.last_decision.status === "APPROVED" ? "approved" : "not approved"}{p.last_decision.notes ? ` — ${p.last_decision.notes}` : ""}{p.last_decision.at ? ` (${new Date(p.last_decision.at).toLocaleDateString("en-IN")})` : ""}</p>}
      <form key={p.id + JSON.stringify(p.pending_change?.changes ?? {})} onSubmit={(e) => save(e, p.id)} className="card stack"><span className={`badge ${p.verification_status === "VERIFIED" ? "ok" : "wait"}`}>{p.verification_status === "VERIFIED" ? "Verified" : p.verification_status === "REJECTED" ? "Not approved" : "Waiting for review"}</span>
      <label className="field">Business name{p.verification_status === "VERIFIED" ? " (verified: changes go to review)" : ""}<input className="input" name="name" defaultValue={p.name} maxLength={120} required /></label>
      <label className="field">FSSAI licence{p.verification_status === "VERIFIED" ? " (verified: changes go to review)" : ""}<input className="input" name="fssai_license" defaultValue={p.fssai_license} maxLength={40} /></label>
      <fieldset style={{ border: 0, padding: 0 }} className="stack"><legend><strong>How you can get food to shelters</strong></legend>{Object.entries(METHOD_LABEL).map(([k, l]) => <label key={k} className="radio"><input type="checkbox" name="m" value={k} defaultChecked={p.fulfillment_methods.includes(k)} />{l}</label>)}</fieldset>
      <label className="field">Districts served (comma separated; empty means everywhere)<input className="input" name="service_areas" defaultValue={(p.service_areas ?? []).join(", ")} /></label>
      <label className="field">Contact phone<input className="input" name="contact_phone" defaultValue={p.contact_phone} maxLength={30} /></label>
      <label className="field">Contact email<input className="input" name="contact_email" type="email" defaultValue={p.contact_email} maxLength={120} /></label>
      <label className="field">Address<input className="input" name="address" defaultValue={p.address} maxLength={300} /></label>
      <label className="field">About the kitchen<textarea className="input" name="business_details" defaultValue={p.business_details} maxLength={1000} rows={3} style={{ padding: 12 }} /></label>
      <button className="btn">Save</button></form>
      <form className="card stack"><h3>Kitchen photo</h3>{p.photos?.profile?.live?.src && <img src={p.photos.profile.live.src} alt={`Current photo of ${p.name}`} width={280} height={158} style={{ width: 280, height: "auto", borderRadius: 16 }} />}
        <PhotoStatus photos={p.photos?.profile} name={p.name} />
        <label className="btn ghost small" style={{ cursor: "pointer", justifySelf: "start" }}>Choose a photo<input type="file" accept="image/jpeg,image/png,image/webp" onChange={(e) => photo(p.id, e.target.files?.[0])} style={{ position: "absolute", left: -999 }} /></label></form></div>)}</>);
}
function PhotoStatus({ photos, name }: { photos: any; name: string }) {
  if (!photos || photos.status == null) return null;
  if (photos.status === "PENDING" && photos.pending) return (<span className="badge wait">New photo waiting for a moderator</span>);
  if (photos.status === "REJECTED") return <span className="badge bad">Photo not approved{photos.note ? `: ${photos.note}` : ""}</span>;
  if (photos.status === "REMOVED") return <span className="badge bad">Photo removed by SecondBowl{photos.note ? `: ${photos.note}` : ""}</span>;
  return null;
}
export default function Page() { return <PortalPage kind="provider">{() => <Kitchen />}</PortalPage>; }
