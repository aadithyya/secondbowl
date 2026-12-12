"use client";
import { useRef, useState } from "react";
import { uploadWithProgress } from "@/lib/client";

// The dispute endpoints take up to 3 photos per message as multipart "photos".
export function MessageForm({ path, onSent, placeholder = "Write a message", busy, setBusy }: {
  path: string; onSent: (data: any) => void; placeholder?: string; busy: boolean; setBusy: (b: boolean) => void }) {
  const [body, setBody] = useState(""); const [files, setFiles] = useState<File[]>([]); const [err, setErr] = useState(""); const [pct, setPct] = useState<number | null>(null);
  const ref = useRef<HTMLInputElement>(null);
  return (<form className="stack" style={{ marginTop: 8 }} onSubmit={async (e) => {
    e.preventDefault(); setErr(""); setBusy(true);
    const fd = new FormData(); fd.append("body", body.trim());
    for (const f of files.slice(0, 3)) fd.append("photos", f);
    const r = await uploadWithProgress<any>(path, fd, setPct);
    setBusy(false); setPct(null);
    if (r.ok) { setBody(""); setFiles([]); if (ref.current) ref.current.value = ""; onSent(r.data); } else setErr(r.data?.message ?? "Could not send that message.");
  }}>
    <textarea className="input" maxLength={2000} rows={3} style={{ padding: 12 }} value={body} onChange={(e) => setBody(e.target.value)} placeholder={placeholder} required />
    <div className="row" style={{ justifyContent: "flex-start", flexWrap: "wrap" }}>
      <label className="btn small ghost" style={{ cursor: "pointer" }}>Add photos<input ref={ref} type="file" accept="image/jpeg,image/png,image/webp" multiple onChange={(e) => setFiles(Array.from(e.target.files ?? []))} style={{ position: "absolute", left: -999 }} /></label>
      {files.length > 0 && <span className="muted">{files.length} photo(s), at most 3</span>}
      <button className="btn small" disabled={busy || !body.trim() || body.trim().length > 2000}>{busy ? (pct != null ? `Sending ${pct}%` : "Sending…") : "Send"}</button>
    </div>
    {err && <p className="err" role="alert">{err}</p>}
  </form>);
}
