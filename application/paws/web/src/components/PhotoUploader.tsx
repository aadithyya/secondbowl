"use client";
import { useRef, useState } from "react";
import { call, uploadWithProgress } from "@/lib/client";
type View = { live: { src: string; srcset: string; width: number; height: number } | null; status: string | null; note: string; pending: { thumb: string; url: string } | null } | undefined;
/** Choose, upload (with progress), replace or remove one photo. New photos are checked by SecondBowl staff before supporters can see them. */
export function PhotoUploader({ label, view, uploadPath, field = "photo", extra, deletePath, onChange, shape = "wide" }: { label: string; view: View; uploadPath: string; field?: string; extra?: Record<string, string>; deletePath?: string; onChange: (data: any) => void; shape?: "wide" | "square" }) {
  const input = useRef<HTMLInputElement>(null); const [pct, setPct] = useState<number | null>(null); const [err, setErr] = useState(""); const [preview, setPreview] = useState<string | null>(null);
  const size = shape === "square" ? { width: 120, height: 120 } : { width: 280, height: 140 };
  async function choose(e: React.ChangeEvent<HTMLInputElement>) {
    const f = e.target.files?.[0]; e.target.value = ""; if (!f) return; setErr("");
    if (!["image/jpeg", "image/png", "image/webp"].includes(f.type)) return setErr("Please choose a JPEG, PNG or WebP photo.");
    if (f.size > 5 * 1024 * 1024) return setErr("The photo must be under 5 MB.");
    setPreview(URL.createObjectURL(f)); setPct(0); const fd = new FormData(); fd.append(field, f); Object.entries(extra ?? {}).forEach(([k, v]) => fd.append(k, v));
    const r = await uploadWithProgress<any>(uploadPath, fd, setPct); setPct(null); setPreview(null);
    if (r.ok) onChange(r.data); else setErr(r.data?.message ?? "The upload failed. Please try again.");
  }
  async function remove() { if (!deletePath) return; setErr(""); const r = await call<any>(deletePath, "DELETE"); r.ok ? onChange(r.data) : setErr(r.data?.message ?? "Could not remove the photo."); }
  const shown = preview ?? view?.pending?.thumb ?? view?.live?.src;
  return (<div className="card" style={{ gap: 8 }}><h3>{label}</h3>
    <div style={{ ...size, borderRadius: 16, overflow: "hidden", background: "var(--surface-alt)", display: "grid", placeItems: "center" }}>
      {shown ? <img src={shown} srcSet={!preview && !view?.pending ? view?.live?.srcset : undefined} sizes="280px" width={size.width} height={size.height} alt={label} style={{ width: "100%", height: "100%", objectFit: "cover" }} /> : <span className="muted">No photo yet</span>}</div>
    {pct !== null && <div role="progressbar" aria-valuenow={pct} aria-valuemin={0} aria-valuemax={100} aria-label="Upload progress" style={{ height: 8, background: "var(--border)", borderRadius: 4 }}><div style={{ width: `${pct}%`, height: 8, background: "var(--accent)", borderRadius: 4 }} /></div>}
    {pct !== null && <span className="muted" aria-live="polite">Uploading… {pct}%</span>}
    {view?.status === "PENDING" && <span className="badge wait">Waiting for review. Supporters can’t see it yet{view.live ? "; the earlier photo stays live" : ""}.</span>}
    {view?.status === "APPROVED" && <span className="badge ok">Live</span>}
    {view?.status === "REJECTED" && <p className="err" role="alert">Not accepted: {view.note || "no reason given"}. Please upload a different photo.</p>}
    {err && <p className="err" role="alert">{err}</p>}
    <div className="row" style={{ justifyContent: "flex-start", flexWrap: "wrap" }}>
      <button className="btn small ghost" onClick={() => input.current?.click()} disabled={pct !== null}>{view?.live || view?.pending ? "Replace photo" : "Choose a photo"}</button>
      {deletePath && (view?.live || view?.pending) && <button className="btn small ghost" onClick={remove} disabled={pct !== null}>Remove</button>}</div>
    <input ref={input} type="file" accept="image/jpeg,image/png,image/webp" onChange={choose} style={{ position: "absolute", left: -999 }} aria-label={`${label}: choose a file`} />
    <span className="muted">Staff check every new photo before it is shown. Location data is removed.</span></div>);
}
