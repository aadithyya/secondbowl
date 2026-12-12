"use client";
import Link from "next/link";
import { use, useState } from "react";
import { AdminPage } from "@/components/AdminPage";
import { History } from "@/components/History";
import { call } from "@/lib/client";
import { useGet } from "@/lib/hooks";
import { DISPUTE_CATEGORIES } from "@/lib/disputes";
import { DISPUTE_STATUS, inr, METHOD_LABEL, STATUS_LABEL } from "@/lib/format";
const NEXT: Record<string, [string, string]> = { PAID: ["Mark accepted", "PROVIDER_CONFIRMED"], PROVIDER_CONFIRMED: ["Start preparing", "PREPARING"], PREPARING: ["Mark dispatched", "FULFILLMENT_IN_PROGRESS"], FULFILLMENT_IN_PROGRESS: ["Mark delivered", "DELIVERED"] };
const REFUNDABLE = ["PAID", "PROVIDER_REJECTED", "PROVIDER_CONFIRMED", "PREPARING", "FULFILLMENT_IN_PROGRESS"];
function Detail({ refId, isAdmin }: { refId: string; isAdmin: boolean }) {
  const { data: o, loading, reload } = useGet<any>(`/admin/orders/${refId}/`); const [note, setNote] = useState(""); const [err, setErr] = useState(""); const [cat, setCat] = useState("OTHER"); const [desc, setDesc] = useState("");
  async function act(path: string, body: any, then?: () => void) { setErr(""); const r = await call<any>(path, "POST", body); if (r.ok) { then?.(); reload(); } else setErr(r.data?.message ?? "Something went wrong."); }
  if (loading) return <p>Loading…</p>; if (!o) return <p>We couldn’t find that order.</p>;
  const next = o.fulfillment_method === "MANUAL" ? NEXT[o.status] : undefined; const openD = o.disputes.some((d: any) => d.status !== "RESOLVED");
  return (<><p><Link href="/admin/orders">← All orders</Link></p><h1>{o.reference}</h1><p><strong>{STATUS_LABEL[o.status] ?? o.status}</strong></p>
    <div className="cols"><div className="card"><h3>Order</h3><dl className="kv"><dt>Supporter</dt><dd>{o.supporter}</dd><dt>Shelter</dt><dd><Link href={`/admin/shelters/${o.shelter.slug}`}>{o.shelter.name}</Link></dd><dt>Kitchen</dt><dd>{o.provider}</dd><dt>Fulfilment</dt><dd>{METHOD_LABEL[o.fulfillment_method]}</dd><dt>Food</dt><dd>{inr(o.subtotal_paise)}</dd><dt>Delivery</dt><dd>{inr(o.delivery_fee_paise)}</dd><dt>Tax</dt><dd>{inr(o.tax_paise)}</dd><dt>Total</dt><dd><strong>{inr(o.total_paise)}</strong></dd></dl>
      <div>{o.items.map((i: any) => <div key={i.id}>{i.quantity} × {i.name}</div>)}</div>{o.delivery_to && <div className="note"><strong>Deliver to:</strong> {o.delivery_to.address} · {o.delivery_to.phone}{o.delivery_to.instructions ? ` · ${o.delivery_to.instructions}` : ""}</div>}</div>
      <div className="card"><h3>Confirmed so far</h3><dl className="kv"><dt>Kitchen delivery</dt><dd>{o.provider_delivery.marked ? "Marked delivered" : "Not yet"}</dd><dt>Shelter receipt</dt><dd>{o.shelter_receipt ? (o.shelter_receipt.has_discrepancy ? "Received, with a problem" : "Received") : "Not yet"}</dd><dt>Feeding update</dt><dd>{o.feeding_report ? "Shared" : "Not yet"}</dd></dl>
        {o.shelter_receipt?.has_discrepancy && <p className="note">{o.shelter_receipt.lines.map((l: any) => `${l.item}: ${l.received} of ${l.ordered}`).join(", ")}</p>}
        {o.feeding_report && <><p>{o.feeding_report.notes}</p>{o.feeding_report.photos.length > 0 && <div className="photos">{o.feeding_report.photos.map((x: any, i: number) => <a key={i} href={x.url} target="_blank" rel="noreferrer"><img src={x.thumb ?? x.url} alt="Photo shared by the shelter" loading="lazy" /></a>)}</div>}</>}</div></div>
    {o.disputes.length > 0 && <><h2>Disputes</h2><ul className="list">{o.disputes.map((d: any) => <li key={d.id} className="card"><div className="row"><Link href={`/admin/disputes/${d.id}`}><strong>{d.category}</strong></Link><span className={`badge ${d.status === "RESOLVED" ? "ok" : "wait"}`}>{DISPUTE_STATUS[d.status] ?? d.status}</span></div><span>{d.reason}</span>{d.notes && <span className="muted">Decision: {d.notes}</span>}</li>)}</ul></>}
    <h2>Actions</h2><div className="card stack">{err && <p className="err" role="alert">{err}</p>}
      {next ? <><label className="field">Note (optional): how did you hear?<input className="input" value={note} onChange={(e) => setNote(e.target.value)} /></label><button className="btn small" onClick={() => act(`/ops/orders/${o.reference}/advance/`, { to: next[1], note }, () => setNote(""))}>{next[0]}</button></> : <p className="muted">{o.fulfillment_method === "MANUAL" ? "No manual step is available at this status." : "This kitchen updates its own orders in the kitchen portal."}</p>}
      {isAdmin && (REFUNDABLE.includes(o.status) || o.status === "REFUND_PENDING") && <><label className="field">{o.status === "REFUND_PENDING" ? "How was the refund paid? (transfer reference)" : "Why is this being refunded?"}<input className="input" value={note} onChange={(e) => setNote(e.target.value)} /></label>
        {o.status === "REFUND_PENDING" ? <button className="btn small" onClick={() => act(`/admin/orders/${o.reference}/mark-refunded/`, { note }, () => setNote(""))}>Mark refund as paid</button> : <button className="btn small ghost" onClick={() => act(`/admin/orders/${o.reference}/start-refund/`, { note }, () => setNote(""))}>Start refund</button>}
        <p className="muted">Paying money back happens outside this app. These buttons record that it was started and finished.</p></>}</div>
    {!openD && !["PAYMENT_FAILED", "PENDING_PAYMENT", "CANCELLED", "REFUNDED", "COMPLETED"].includes(o.status) && <><h2>Open a dispute</h2><div className="card stack"><p className="muted">Use this when a shelter reports a problem or someone tells us about one. Everyone involved can then reply in the conversation.</p>
      <label className="field">What went wrong<select className="input" value={cat} onChange={(e) => setCat(e.target.value)}>{Object.entries(DISPUTE_CATEGORIES).map(([v, l]) => <option key={v} value={v}>{l}</option>)}</select></label>
      <label className="field">What happened?<textarea className="input" maxLength={1000} value={desc} onChange={(e) => setDesc(e.target.value)} /></label><button className="btn small ghost" disabled={desc.trim().length < 10} onClick={() => act(`/admin/orders/${o.reference}/open-dispute/`, { category: cat, description: desc }, () => setDesc(""))}>Open dispute</button></div></>}
    <h2>History</h2><ol className="list" style={{ gap: 6 }}>{o.events_full.map((e: any, i: number) => <li key={i} className="muted">{new Date(e.at).toLocaleString("en-IN")} · {STATUS_LABEL[e.to] ?? e.to} · {e.actor}{e.note ? ` · ${e.note}` : ""}</li>)}</ol>
    {o.payments.length > 0 && <><h2>Payments</h2><ul className="list">{o.payments.map((p: any, i: number) => <li key={i} className="card"><dl className="kv"><dt>Gateway</dt><dd>{p.gateway}</dd><dt>Reference</dt><dd>{p.ref}</dd><dt>Amount</dt><dd>{inr(p.amount_paise)}</dd><dt>When</dt><dd>{new Date(p.at).toLocaleString("en-IN")}</dd></dl></li>)}</ul></>}
    <History target={`order:${refId}`} /></>);
}
export default function Page({ params }: { params: Promise<{ ref: string }> }) { const { ref } = use(params); return <AdminPage>{({ isAdmin }) => <Detail refId={ref} isAdmin={isAdmin} />}</AdminPage>; }
