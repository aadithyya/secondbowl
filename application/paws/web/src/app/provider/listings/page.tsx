"use client";
import { useEffect, useState } from "react";
import { PortalPage } from "@/components/PortalPage";
import { Bowl } from "@/components/Icons";
import { call, upload } from "@/lib/client";
import { inr, SUITABILITY } from "@/lib/format";

// Real listing JSON from /provider/listings/ (api/onboarding/views.py: listing_json):
//   orderable + ordering_reason (why it can't be ordered, from the one rule in food/models.py)
//   approval { provisional, valid }  ·  missing_info (safety fields still empty)
//   photos { live: {src, srcset}|null, status, note, pending: {thumb, url}|null } (photo moderation feedback)
type PhotoView = { live: { src: string } | null; status: string | null; note: string; pending: { thumb: string } | null } | null;
const PhotoStatus = ({ photos, name }: { photos: PhotoView; name: string }) => {
  if (!photos || photos.status == null) return null;
  if (photos.status === "PENDING" && photos.pending) return <span className="badge wait">Photo waiting for a moderator</span>;
  if (photos.status === "REJECTED") return <span className="badge bad">Photo not approved{photos.note ? `: ${photos.note}` : ""}</span>;
  if (photos.status === "REMOVED") return <span className="badge bad">Photo removed by SecondBowl{photos.note ? `: ${photos.note}` : ""}</span>;
  return null;
};
function Listings() {
  const [provs, setProvs] = useState<any[]>([]); const [rows, setRows] = useState<any[] | null>(null); const [err, setErr] = useState(""); const [msg, setMsg] = useState(""); const [open, setOpen] = useState(false);
  const load = () => call("/provider/listings/").then((r) => setRows(r.ok ? r.data : []));
  useEffect(() => { load(); call("/provider/mine/").then((r) => r.ok && setProvs(r.data)); }, []);
  async function create(e: React.FormEvent<HTMLFormElement>) { e.preventDefault(); setErr(""); const f = new FormData(e.currentTarget);
    const r = await call<any>("/provider/listings/", "POST", { provider_id: Number(f.get("provider") || provs[0]?.id), name: f.get("name"), ingredients: f.get("ingredients"), quantity_label: f.get("qty"), storage_info: f.get("storage"), category: f.get("category"), preparation: f.get("prep"), seasoning: f.get("season"), shelf_life_hours: Number(f.get("shelf")), cross_contamination: f.get("cross"), price_paise: Math.round(Number(f.get("price")) * 100), available_qty: Number(f.get("stock") || 0) });
    if (r.ok) { setMsg("Listing sent for review. It can’t be ordered until it is approved."); setOpen(false); load(); } else setErr(r.data?.message ?? "Please fill in every required field."); }
  async function patch(id: number, body: any) { setErr(""); setMsg(""); const r = await call<any>(`/provider/listings/${id}/`, "PATCH", body); if (r.ok) { setRows((rows ?? []).map((x) => (x.id === id ? r.data : x))); setMsg("Saved."); } else setErr(r.data?.message ?? "Could not save."); }
  async function photo(id: number, file?: File) { if (!file) return; setErr(""); const fd = new FormData(); fd.append("photo", file); const r = await upload<any>(`/provider/listings/${id}/photo/`, fd); if (r.ok) { setRows((rows ?? []).map((x) => (x.id === id ? r.data : x))); setMsg("Photo updated."); } else setErr(r.data?.message ?? "Upload failed."); }
  return (<><div className="row"><h1>Food listings</h1><button className="btn small" onClick={() => setOpen(!open)}>{open ? "Close" : "Add food"}</button></div>
    {provs.filter((p) => p.verification_status !== "VERIFIED").map((p) => <p key={p.id} className="note">{p.name} isn’t verified yet. Listings can’t be ordered until it is.</p>)}
    {err && <p className="err" role="alert">{err}</p>}{msg && <p className="note" role="status">{msg}</p>}
    {open && <form onSubmit={create} className="card stack"><h3>New listing</h3><p className="muted">A person reviews every listing for dog safety before it can be ordered. Write "None" where something truly doesn't apply.</p>
      {provs.length > 1 && <label className="field">Kitchen<select name="provider" className="input">{provs.map((p) => <option key={p.id} value={p.id}>{p.name}</option>)}</select></label>}
      <label className="field">Food name<input className="input" name="name" required /></label><label className="field">Ingredients (all of them)<textarea className="input" name="ingredients" required rows={3} style={{ padding: 12 }} /></label>
      <label className="field">Quantity (for example 1 kg)<input className="input" name="qty" required /></label><label className="field">Storage and handling<input className="input" name="storage" required placeholder="For example: keep cool and dry; use within 24 hours." /></label>
      <label className="field">How was it prepared?<textarea className="input" name="prep" required maxLength={1000} placeholder="For example: boiled in plain water, no oil." /></label>
      <label className="field">Salt, spices, oil or sauces used (write None if none)<input className="input" name="season" required maxLength={200} /></label>
      <label className="field">Best used within (hours)<input className="input" name="shelf" type="number" min="1" max="720" required /></label>
      <label className="field">Cross-contamination notes (shared kitchen, allergens; write None if none)<input className="input" name="cross" required maxLength={300} /></label>
      <label className="field">Type (for example Cooked meals)<input className="input" name="category" maxLength={40} /></label>
      <label className="field">Price (₹)<input className="input" name="price" type="number" min="1" step="0.5" required /></label><label className="field">Stock<input className="input" name="stock" type="number" min="0" required /></label>
      <button className="btn">Send for review</button></form>}
    {rows === null ? <p>Loading…</p> : !rows.length ? <p className="muted">No listings yet.</p> : <ul className="list">{rows.map((l) => { const st = SUITABILITY[l.suitability_status] ?? { label: l.suitability_status, cls: "wait" }; return (
      <li key={l.id} className="card"><div className="fcard" style={{ gridTemplateColumns: "88px 1fr" }}>
        <span className="ftile" style={{ overflow: "hidden" }}>{l.photos?.live?.src ? <img src={l.photos.live.src} width={88} height={88} alt={`Photo of ${l.name}`} style={{ width: "100%", height: "100%", objectFit: "cover" }} /> : l.photos?.pending?.thumb ? <img src={l.photos.pending.thumb} width={88} height={88} alt={`New photo of ${l.name}, waiting for review`} style={{ width: "100%", height: "100%", objectFit: "cover" }} /> : <Bowl />}</span>
        <div className="stack" style={{ gap: 4 }}><h3>{l.name}</h3><span className="muted">{l.quantity_label}{l.category ? ` · ${l.category}` : ""}</span><span className={`badge ${st.cls}`}>{st.label}</span>{l.paused && <span className="badge wait">Paused: hidden from supporters</span>}<span className="price">{inr(l.price_paise)} · {l.available_qty} in stock</span></div></div>
        {!l.orderable && <p className="note">Why it can’t be ordered: {l.ordering_reason}{l.missing_info?.length ? ` Missing: ${l.missing_info.join(", ")}.` : ""}</p>}
        <PhotoStatus photos={l.photos} name={l.name} />
        <form className="row" style={{ flexWrap: "wrap", justifyContent: "flex-start" }} onSubmit={(e) => { e.preventDefault(); const f = new FormData(e.currentTarget); patch(l.id, { price_paise: Math.round(Number(f.get("price")) * 100), available_qty: Number(f.get("stock")) }); }}>
          <label className="field" style={{ width: 110 }}>Price (₹)<input className="input" name="price" type="number" min="1" step="0.5" defaultValue={l.price_paise / 100} /></label>
          <label className="field" style={{ width: 90 }}>Stock<input className="input" name="stock" type="number" min="0" defaultValue={l.available_qty} /></label>
          <button className="btn small">Save</button>
          <button type="button" className="btn small ghost" onClick={() => patch(l.id, { paused: !l.paused })}>{l.paused ? "Resume selling" : "Pause"}</button>
          {l.suitability_status === "NEEDS_INFO" && <button type="button" className="btn small" onClick={async () => { const r = await call<any>(`/provider/listings/${l.id}/resubmit/`, "POST"); if (r.ok) { setRows((rows ?? []).map((x) => (x.id === l.id ? r.data : x))); setMsg("Sent for review again."); } else setErr(r.data?.message ?? "Could not send it for review."); }}>Send for review again</button>}
          <label className="btn small ghost" style={{ cursor: "pointer" }}>Photo<input type="file" accept="image/jpeg,image/png,image/webp" onChange={(e) => photo(l.id, e.target.files?.[0])} style={{ position: "absolute", left: -999 }} aria-label={`Upload photo for ${l.name}`} /></label></form>
        <details><summary><strong>Edit food details</strong></summary>
          <form className="stack" style={{ marginTop: 8 }} onSubmit={(e) => { e.preventDefault(); const f = new FormData(e.currentTarget); patch(l.id, { name: f.get("name"), ingredients: f.get("ingredients"), storage_info: f.get("storage"), quantity_label: f.get("qty"), category: f.get("category"), preparation: f.get("prep"), seasoning: f.get("season"), shelf_life_hours: Number(f.get("shelf")), cross_contamination: f.get("cross") }); }}>
            <p className="note">Changing the name, ingredients, storage or quantity sends this food back for review, and it can’t be ordered until it is approved again.</p>
            <label className="field">Food name<input className="input" name="name" defaultValue={l.name} required /></label><label className="field">Ingredients<textarea className="input" name="ingredients" defaultValue={l.ingredients} required /></label>
            <label className="field">Quantity<input className="input" name="qty" defaultValue={l.quantity_label} required /></label><label className="field">Storage and handling<input className="input" name="storage" defaultValue={l.storage_info} required /></label>
            <label className="field">Preparation<textarea className="input" name="prep" defaultValue={l.preparation} maxLength={1000} required /></label><label className="field">Salt and seasoning<input className="input" name="season" defaultValue={l.seasoning} maxLength={200} required /></label><label className="field">Best used within (hours)<input className="input" name="shelf" type="number" min="1" max="720" defaultValue={l.shelf_life_hours ?? ""} required /></label><label className="field">Cross-contamination notes<input className="input" name="cross" defaultValue={l.cross_contamination} maxLength={300} required /></label>
            <label className="field">Type<input className="input" name="category" defaultValue={l.category} maxLength={40} /></label><button className="btn small">Save and send for review</button></form></details>
        <span className="muted">Changing the price or stock doesn’t need a new review. Changing ingredients or storage does.</span></li>); })}</ul>}</>);
}
export default function ProviderListings() { return <PortalPage kind="provider">{() => <Listings />}</PortalPage>; }
