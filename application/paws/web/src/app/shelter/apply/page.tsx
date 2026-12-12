"use client";
import Link from "next/link";
import { useState } from "react";
import { BackBar } from "@/components/BackBar";
import { Page } from "@/components/Page";
import { useSession } from "@/components/SessionProvider";
import { upload } from "@/lib/client";
import { useGet } from "@/lib/hooks";
function Resubmit({ slug, onDone }: { slug: string; onDone: () => void }) {
  const [err, setErr] = useState(""); const [busy, setBusy] = useState(false);
  async function go(e: React.FormEvent<HTMLFormElement>) { e.preventDefault(); setErr(""); const f = new FormData(e.currentTarget); const files = (f.getAll("documents") as File[]).filter((x) => x.size > 0);
    if (files.length > 3 || files.some((x) => x.size > 5 * 1024 * 1024)) return setErr("Attach up to 3 documents, each under 5 MB."); setBusy(true); const r = await upload<any>(`/shelter-applications/${slug}/resubmit/`, f); setBusy(false); r.ok ? onDone() : setErr(r.data?.message ?? "Something went wrong."); }
  return <details><summary><strong>Fix it and send it again</strong></summary><form onSubmit={go} className="stack" style={{ marginTop: 8 }}><p className="muted">Fill in only what you want to change.</p>
    <label className="field">Shelter name<input className="input" name="name" maxLength={120} /></label><label className="field">Full address<textarea className="input" name="private_address" /></label><label className="field">Phone<input className="input" name="private_phone" maxLength={30} /></label>
    <label className="field">New documents (optional)<input className="input" name="documents" type="file" accept="application/pdf,image/jpeg,image/png,image/webp" multiple style={{ padding: 12, height: "auto" }} /></label>
    {err && <p className="err" role="alert">{err}</p>}<button className="btn small" disabled={busy}>{busy ? "Sending…" : "Send again"}</button></form></details>;
}
export default function ShelterApply() {
  const { me, refresh } = useSession(); const mine = useGet<any[]>("/shelter-applications/mine/"); const [err, setErr] = useState(""); const [busy, setBusy] = useState(false); const [sent, setSent] = useState(false);
  async function submit(e: React.FormEvent<HTMLFormElement>) { e.preventDefault(); setErr(""); const f = new FormData(e.currentTarget); const files = (f.getAll("documents") as File[]).filter((x) => x.size > 0);
    if (files.length < 1 || files.length > 3) return setErr("Attach 1 to 3 supporting documents."); if (files.some((x) => x.size > 5 * 1024 * 1024)) return setErr("Each document must be under 5 MB.");
    setBusy(true); const r = await upload<any>("/shelter-applications/", f); setBusy(false); if (r.ok) { await refresh(); mine.reload(); setSent(true); } else setErr(r.data?.message ?? "Something went wrong."); }
  return (<Page top={false}><BackBar title="Register your shelter" />
    {me === null ? <p>Please <Link href="/login?next=/shelter/apply">log in</Link> first.</p> : <>
      {(mine.data ?? []).length > 0 && <><h2>Your applications</h2><ul className="list">{mine.data!.map((a) => <li key={a.slug} className="card"><h3>{a.name}</h3><span className={`badge ${a.verification_status === "VERIFIED" ? "ok" : a.verification_status === "REJECTED" ? "bad" : "wait"}`}>{a.verification_status === "VERIFIED" ? "Verified" : a.verification_status === "REJECTED" ? "Not approved" : "Waiting for review"}</span>{a.reviewer_notes && <span>Reviewer: {a.reviewer_notes}</span>}<Link href="/shelter">Open the shelter portal</Link>{a.verification_status === "REJECTED" && <Resubmit slug={a.slug} onDone={() => { mine.reload(); refresh(); }} />}</li>)}</ul></>}
      {sent ? <p className="note" role="status">Application received. A SecondBowl admin will review it. Your shelter appears to supporters only after it is verified.</p> :
        <form onSubmit={submit} className="stack"><h1>Apply for verification</h1><p className="muted">A shelter is never public just because it registered. We check your documents first.</p>
          <label className="field">Shelter name<input className="input" name="name" required maxLength={120} /></label>
          <label className="field">Locality<input className="input" name="locality" required maxLength={80} /></label><label className="field">District<input className="input" name="district" required maxLength={60} /></label>
          <label className="field">About the shelter<textarea className="input" name="description" maxLength={600} /></label>
          <label className="field">Number of dogs<input className="input" name="dog_count" type="number" min={0} /></label>
          <label className="field">What you need right now<input className="input" name="current_need" maxLength={200} /></label><label className="field">When food can be received<input className="input" name="receiving_hours" maxLength={120} /></label>
          <label className="field">Full address (never shown publicly)<textarea className="input" name="private_address" required /></label><label className="field">Phone (never shown publicly)<input className="input" name="private_phone" required maxLength={30} /></label>
          <label className="field">Supporting documents (1 to 3: registration, licence, photos of the premises)<input className="input" name="documents" type="file" accept="application/pdf,image/jpeg,image/png,image/webp" multiple style={{ padding: 12, height: "auto" }} /></label>
          {err && <p className="err" role="alert">{err}</p>}<button className="btn" disabled={busy}>{busy ? "Sending…" : "Send application"}</button></form>}</>}</Page>);
}
