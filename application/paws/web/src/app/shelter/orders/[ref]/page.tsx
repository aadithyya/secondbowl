"use client";
import Link from "next/link";
import { use, useEffect, useState } from "react";
import { PortalPage } from "@/components/PortalPage";
import { Timeline } from "@/components/Timeline";
import { call, upload } from "@/lib/client";
import { METHOD_LABEL, STATUS_LABEL } from "@/lib/format";
const COND: [string, string][] = [["OK", "Everything is fine"], ["DAMAGED", "Some food is damaged"], ["MISSING_ITEMS", "Some items are missing"], ["OTHER", "Another problem"]];
function Detail({ refId }: { refId: string }) {
  const [o, setO] = useState<any>(null); const [missing, setMissing] = useState(false); const [err, setErr] = useState(""); const [busy, setBusy] = useState(false); const [qty, setQty] = useState<Record<number, number>>({});
  useEffect(() => { call("/shelter/orders/").then((r) => { const f = r.ok ? r.data.find((x: any) => x.reference === refId) : null; if (!f) setMissing(true); else { setO(f); setQty(Object.fromEntries(f.items.map((i: any) => [i.id, i.quantity]))); } }); }, [refId]);
  if (missing) return <p>We couldn’t find that order for your shelter.</p>; if (!o) return <p>Loading…</p>;
  const rc = o.shelter_receipt, fr = o.feeding_report;
  async function receipt(e: React.FormEvent<HTMLFormElement>) { e.preventDefault(); setBusy(true); setErr(""); const f = new FormData(e.currentTarget);
    const r = await call<any>(`/shelter/orders/${refId}/receipt/`, "POST", { lines: o.items.map((i: any) => ({ item_id: i.id, received_qty: qty[i.id] })), condition: f.get("condition"), notes: f.get("notes") }); setBusy(false); r.ok ? setO(r.data) : setErr(r.data?.message ?? "Something went wrong."); }
  async function report(e: React.FormEvent<HTMLFormElement>) { e.preventDefault(); setErr(""); const f = new FormData(e.currentTarget); const files = (f.getAll("photos") as File[]).filter((x) => x.size > 0);
    if (files.length > 5) return setErr("Please choose at most 5 photos."); if (files.some((x) => x.size > 5 * 1024 * 1024)) return setErr("Each photo must be under 5 MB.");
    setBusy(true); const r = await upload<any>(`/shelter/orders/${refId}/feeding-report/`, f); setBusy(false); r.ok ? setO(r.data) : setErr(r.data?.message ?? "Something went wrong."); }
  return (<><div className="topbar"><Link className="icon-btn" href="/shelter" aria-label="Back to orders">←</Link><strong>{o.reference}</strong><span /></div>
    <p><strong>{STATUS_LABEL[o.status] ?? o.status}</strong></p>
    <div className="card"><div>{o.items.map((i: any) => <div key={i.id}>{i.quantity} × {i.name}</div>)}</div><span className="muted">From {o.provider} · {METHOD_LABEL[o.fulfillment_method]}</span></div>
    {o.status !== "CANCELLED" && <><h2>Progress</h2><Timeline steps={o.timeline} /></>}
    {o.status === "DELIVERED" && <form onSubmit={receipt} className="stack"><h2>Confirm what arrived</h2><p className="muted">Check the food, then tell us what you actually received.</p>
      {o.items.map((i: any) => <label key={i.id} className="field">{i.name} (ordered {i.quantity})<input className="input" type="number" min={0} max={i.quantity} value={qty[i.id] ?? 0} onChange={(e) => setQty({ ...qty, [i.id]: Math.max(0, Math.min(i.quantity, Number(e.target.value) || 0)) })} /></label>)}
      <label className="field">Condition<select name="condition" className="input" defaultValue="OK">{COND.map(([v, l]) => <option key={v} value={v}>{l}</option>)}</select></label>
      <label className="field">Notes (optional)<textarea name="notes" className="input" maxLength={500} rows={3} style={{ padding: 12 }} /></label>
      {err && <p className="err" role="alert">{err}</p>}<button className="btn" disabled={busy}>{busy ? "Saving…" : "Confirm receipt"}</button></form>}
    {rc && <div className="card fact yes"><h3>Receipt confirmed</h3><span>{rc.has_discrepancy ? "A problem was recorded: " + rc.lines.map((l: any) => `${l.item} ${l.received} of ${l.ordered}`).join(", ") + "." : "Everything arrived as ordered."}</span></div>}
    {o.status === "SHELTER_RECEIVED" && <form onSubmit={report} className="stack"><h2>Share a feeding update</h2><p className="muted">Optional. The supporter who ordered will see this. Please avoid photos of people’s faces or private documents.</p>
      <label className="field">What happened?<textarea name="notes" className="input" required maxLength={1000} rows={4} style={{ padding: 12 }} placeholder="For example: all dogs were fed at 6pm." /></label>
      <label className="field">Photos (up to 5)<input name="photos" type="file" accept="image/jpeg,image/png,image/webp" multiple className="input" style={{ padding: 12, height: "auto" }} /></label>
      {err && <p className="err" role="alert">{err}</p>}<button className="btn" disabled={busy}>{busy ? "Sending…" : "Send update"}</button></form>}
    {fr && <div className="card fact yes"><h3>Update shared</h3><span>{fr.notes}</span>{fr.photos.length > 0 && <div className="photos">{fr.photos.map((p: any, i: number) => <img key={i} src={p.url} alt="Photo you shared" loading="lazy" />)}</div>}</div>}
    <ReportProblem refId={refId} o={o} /></>);
}
// Shelter staff report problems the same way supporters do: GET /orders/<ref>/disputes/ for the
// categories allowed for this role, POST to open one. The thread lives at /disputes/<id>.
function ReportProblem({ refId, o }: { refId: string; o: any }) {
  const [opts, setOpts] = useState<any>(null); const [category, setCategory] = useState(""); const [desc, setDesc] = useState(""); const [err, setErr] = useState(""); const [busy, setBusy] = useState(false);
  useEffect(() => { call<any>(`/orders/${refId}/disputes/`).then((r) => r.ok && setOpts(r.data)); }, [refId]);
  if (!opts || (!opts.can_open && !opts.open_dispute && !(opts.disputes ?? []).length)) return null;
  return (<div className="card" style={{ marginTop: 12 }}><h3>Report a problem with this order</h3>
    {(opts.disputes ?? []).length > 0 && <ul className="list">{opts.disputes.map((d: any) => <li key={d.id}><Link href={`/disputes/${d.id}`}>{d.category} · {d.status}</Link></li>)}</ul>}
    {opts.can_open && <div className="stack" style={{ marginTop: 8 }}>
      <label className="field">What went wrong?<select className="input" value={category} onChange={(e) => setCategory(e.target.value)}>
        <option value="">Choose one</option>{opts.categories?.map((c: any) => <option key={c.key} value={c.key}>{c.label}</option>)}</select></label>
      <label className="field">Tell us more<textarea className="input" maxLength={1000} rows={3} style={{ padding: 12 }} value={desc} onChange={(e) => setDesc(e.target.value)} placeholder="Describe the problem (at least 10 characters)" /></label>
      {err && <p className="err" role="alert">{err}</p>}
      <button className="btn small" disabled={busy || !category || desc.trim().length < 10} onClick={async () => { setBusy(true); const r = await call<any>(`/orders/${refId}/disputes/`, "POST", { category, description: desc }); setBusy(false); if (r.ok) setOpts({ ...opts, can_open: false, open_dispute: r.data.id }); else setErr(r.data?.message ?? "Could not send the report."); }}>Send to SecondBowl</button></div>}
    {opts.open_dispute && !opts.can_open && <Link href={`/disputes/${opts.open_dispute}`}>Open the conversation</Link>}</div>);
}
export default function ShelterOrder({ params }: { params: Promise<{ ref: string }> }) { const { ref } = use(params); return <PortalPage kind="shelter">{() => <Detail refId={ref} />}</PortalPage>; }
