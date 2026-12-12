"use client";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { use, useCallback, useEffect, useState } from "react";
import { BackBar } from "@/components/BackBar";
import { Page } from "@/components/Page";
import { Timeline } from "@/components/Timeline";
import { call } from "@/lib/client";
import { inr, METHOD_LABEL, STATUS_LABEL } from "@/lib/format";
export default function OrderPage({ params }: { params: Promise<{ ref: string }> }) {
  const { ref } = use(params);
  const [o, setO] = useState<any>(null); const [state, setState] = useState<"loading" | "ok" | "login" | "missing">("loading");
  const router = useRouter(); const [err, setErr] = useState(""); const [busy, setBusy] = useState(false); const [askCancel, setAskCancel] = useState(false);
  const load = useCallback(async () => { const r = await call(`/orders/${ref}/`); if (r.ok) { setO(r.data); setState("ok"); } else setState(r.status === 403 ? "login" : "missing"); }, [ref]);
  useEffect(() => { load(); }, [load]);
  if (state === "loading") return <Page top={false}><p>Loading your order…</p></Page>;
  if (state === "login") return <Page top={false}><p>Please <Link href={`/login?next=/orders/${ref}`}>log in</Link> to see this order.</p></Page>;
  if (state === "missing") return <Page top={false}><p>We couldn’t find that order.</p></Page>;
  const rc = o.shelter_receipt, fr = o.feeding_report, dv = o.provider_delivery;
  async function act(path: string, body?: any) { setBusy(true); setErr(""); const r = await call<any>(path, "POST", body); setBusy(false); if (r.ok) { setO(r.data); return r.data; } setErr(r.data?.message ?? "Something went wrong."); return null; }
  const retry = async () => { if (await act(`/orders/${ref}/retry-payment/`)) router.push(`/pay/${ref}`); };
  const cancel = async () => { if (await act(`/orders/${ref}/cancel/`)) setAskCancel(false); };
  const DISPUTABLE = ["PROVIDER_CONFIRMED", "PREPARING", "FULFILLMENT_IN_PROGRESS", "DELIVERED", "SHELTER_RECEIVED", "FEEDING_REPORTED"];
  const steps = o.status === "CANCELLED" ? [] : [{ label: "Order placed", state: "done" as const }, ...o.timeline.map((t: any) => t.label === "Paid" ? { ...t, label: "Payment confirmed" } : t.label === "Preparing" ? { ...t, label: "Food preparation" } : t.label === "On the way" ? { ...t, label: "Dispatched" } : t.label === "Shelter received" ? { ...t, label: "Shelter receipt confirmed" } : t.label === "Feeding report" ? { ...t, label: "Feeding update submitted" } : t)];
  return (<Page top={false}><BackBar title="Order" />
    <h1 style={{ marginBottom: 2 }}>{o.reference}</h1>
    <p><strong>{STATUS_LABEL[o.status] ?? o.status}</strong></p>
    <div className="card"><div className="muted">For <Link href={`/shelters/${o.shelter.slug}`}>{o.shelter.name}</Link> · from {o.provider} · {METHOD_LABEL[o.fulfillment_method]}</div>
      <div>{o.items.map((i: any) => `${i.quantity} × ${i.name}`).join(", ")}</div>
      <div className="totals"><div className="totals-row"><span>Food</span><span>{inr(o.subtotal_paise)}</span></div><div className="totals-row"><span>Delivery</span><span>{o.delivery_fee_paise ? inr(o.delivery_fee_paise) : "Free"}</span></div><div className="totals-row grand"><span>Total</span><span>{inr(o.total_paise)}</span></div></div></div>
    {o.status === "PENDING_PAYMENT" && <p style={{ marginTop: 12 }}><Link className="btn" href={`/pay/${ref}`}>Continue to payment</Link></p>}
    {(o.status === "PENDING_PAYMENT" || o.status === "PAYMENT_FAILED") && <div className="stack" style={{ marginTop: 12 }}>
      {o.status === "PAYMENT_FAILED" && <button className="btn" disabled={busy} onClick={retry}>Try payment again</button>}
      {askCancel ? <div className="note" role="alert">Cancel this order? The food goes back on sale.<div className="row" style={{ marginTop: 8 }}><button className="btn small" disabled={busy} onClick={cancel}>Yes, cancel</button><button className="btn small ghost" onClick={() => setAskCancel(false)}>Keep it</button></div></div> : <button className="btn ghost" onClick={() => setAskCancel(true)}>Cancel order</button>}</div>}
    {err && <p className="err" role="alert" style={{ marginTop: 10 }}>{err}</p>}
    {steps.length > 0 && <><h2>Progress</h2><Timeline steps={steps} /></>}
    <h2>What has been confirmed</h2>
    <div className="stack">
      <div className={`card fact ${dv.marked ? "yes" : ""}`}><h3>Kitchen delivery</h3><span>{dv.marked ? "The kitchen marked this delivered." : "Not yet."}</span></div>
      <div className={`card fact ${rc ? "yes" : ""}`}><h3>Shelter receipt</h3>{rc ? <span>The shelter confirmed receipt. {rc.has_discrepancy ? "They noted a problem: " + rc.lines.map((l: any) => `${l.item} ${l.received} of ${l.ordered}`).join(", ") + "." : "Everything arrived as ordered."}</span> : <span>Not yet. Delivery by the kitchen is not the same as the shelter confirming.</span>}</div>
      <div className={`card fact ${fr ? "yes" : ""}`}><h3>Feeding update</h3>{fr ? <><span>{fr.notes}</span>{fr.photos.length > 0 && <div className="photos">{fr.photos.map((p: any, i: number) => <img key={i} src={p.url} alt="Photo shared by the shelter" loading="lazy" />)}</div>}<span className="muted">{fr.what_this_shows}</span></> : <span>The shelter hasn’t shared an update yet. Updates are optional.</span>}</div>
    </div>
    {o.dispute && <div className="card" style={{ marginTop: 12 }}><h3>Problem reported</h3><span className={`badge ${o.dispute.status === "OPEN" ? "wait" : "ok"}`}>{o.dispute.status === "OPEN" ? "Our team is looking into it" : o.dispute.resolution === "REFUND" ? "Resolved: refund" : "Resolved"}</span><span className="muted">{o.dispute.reason}</span>{o.dispute.notes && <span>{o.dispute.notes}</span>}<Link href={`/disputes/${o.dispute.id}`}>Open the conversation</Link></div>}
    {DISPUTABLE.includes(o.status) && !o.dispute && <ReportProblem ref={ref} busy={busy} act={act} />}
    <p style={{ marginTop: 16 }}><button className="btn ghost" onClick={load}>Refresh</button></p>
  </Page>);
}
function ReportProblem({ ref: ref, busy, act }: { ref: string; busy: boolean; act: (path: string, body?: any) => Promise<any> }) {
  // GET /orders/<ref>/disputes/ tells us the categories allowed for this order's status and the caller's role.
  const [opts, setOpts] = useState<any>(null);
  useEffect(() => { call<any>(`/orders/${ref}/disputes/`).then((r) => r.ok && setOpts(r.data)); }, [ref]);
  const [category, setCategory] = useState(""); const [reason, setReason] = useState(""); const [err, setErr] = useState("");
  if (!opts) return null;
  if (!opts.can_open && !opts.open_dispute) return null;
  return (<details className="card" style={{ marginTop: 12 }}><summary><strong>Report a problem with this order</strong></summary>
    {opts.open_dispute ? <p className="muted" style={{ marginTop: 8 }}>A problem is already open for this order. <Link href={`/disputes/${opts.open_dispute}`}>Open that conversation</Link> to add more.</p>
      : <div className="stack" style={{ marginTop: 8 }}>
        <label className="field">What went wrong?
          <select className="input" value={category} onChange={(e) => setCategory(e.target.value)}>
            <option value="">Choose one</option>
            {opts.categories?.map((c: any) => <option key={c.key} value={c.key}>{c.label}</option>)}
          </select></label>
        <label className="field">Tell us more<textarea className="input" maxLength={1000} rows={3} value={reason} onChange={(e) => setReason(e.target.value)} placeholder="Describe the problem (at least 10 characters)" /></label>
        {err && <p className="err" role="alert">{err}</p>}
        <button className="btn small" disabled={busy || !category || reason.trim().length < 10}
          onClick={async () => { const r = await call<any>(`/orders/${ref}/disputes/`, "POST", { category, description: reason }); if (r.ok) { setOpts({ ...opts, open_dispute: r.data.id, can_open: false }); } else setErr(r.data?.message ?? "Could not send the report."); }}>Send to our team</button>
      </div>}</details>);
}
