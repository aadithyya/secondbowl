"use client";
import Link from "next/link";
import { use, useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { BackBar } from "@/components/BackBar";
import { Page } from "@/components/Page";
import { call } from "@/lib/client";
import { inr, METHOD_LABEL } from "@/lib/format";
export default function Pay({ params }: { params: Promise<{ ref: string }> }) {
  const { ref } = use(params); const router = useRouter();
  const [o, setO] = useState<any>(null); const [mode, setMode] = useState(""); const [busy, setBusy] = useState(false); const [err, setErr] = useState(""); const [state, setState] = useState<"loading" | "ok" | "login" | "missing">("loading");
  useEffect(() => { call(`/orders/${ref}/`).then((r) => { if (r.ok) { setO(r.data); setState("ok"); if (r.data.status !== "PENDING_PAYMENT") router.replace(`/orders/${ref}`); } else setState(r.status === 403 ? "login" : "missing"); }); call("/config/").then((r) => setMode(r.data?.payment_mode ?? "")); }, [ref, router]);
  if (state === "loading") return <Page top={false}><p>Loading…</p></Page>;
  if (state === "login") return <Page top={false}><p>Please <Link href={`/login?next=/pay/${ref}`}>log in</Link> to pay for this order.</p></Page>;
  if (state === "missing") return <Page top={false}><p>We couldn’t find that order.</p></Page>;
  async function pay() { setBusy(true); setErr(""); const r = await call(`/orders/${ref}/test-pay/`, "POST"); setBusy(false); r.ok ? router.push(`/orders/${ref}/success`) : setErr("Payment didn’t go through. Please try again."); }
  return (<Page top={false}><BackBar title="Payment" />
    <div className="card"><h3>{o.shelter.name}</h3><span className="muted">{o.items.map((i: any) => `${i.quantity} × ${i.name}`).join(", ")} · {METHOD_LABEL[o.fulfillment_method]}</span>
      <div className="totals"><div className="totals-row"><span>Food</span><span>{inr(o.subtotal_paise)}</span></div><div className="totals-row"><span>Delivery</span><span>{o.delivery_fee_paise ? inr(o.delivery_fee_paise) : "Free"}</span></div><div className="totals-row grand"><span>Total</span><span>{inr(o.total_paise)}</span></div></div></div>
    <h2>Payment method</h2>
    {mode === "test" ? <><label className="radio-card"><input type="radio" checked readOnly /><span>Test payment · no real money is taken</span></label>
      <p className="note" style={{ marginTop: 10 }}>This is a test. SecondBowl is not taking real payments yet.</p>
      {err && <p className="err" role="alert">{err}</p>}<div style={{ marginTop: 12 }}><button className="btn" disabled={busy} onClick={pay}>{busy ? "Paying…" : `Pay ${inr(o.total_paise)} (test)`}</button></div></>
      : <p className="note">Online payment isn’t available yet. Your order is held for a short time.</p>}
    <p style={{ textAlign: "center", marginTop: 12 }}><Link href={`/orders/${ref}`} style={{ fontWeight: 700, color: "var(--accent)" }}>Manage or cancel this order</Link></p>
  </Page>);
}
