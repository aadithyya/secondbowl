"use client";
import Link from "next/link";
import { use, useEffect, useState } from "react";
import { AnimalCharacter } from "@/components/AnimalCharacter";
import { Page } from "@/components/Page";
import { call } from "@/lib/client";
import { inr, METHOD_LABEL } from "@/lib/format";
export default function Success({ params }: { params: Promise<{ ref: string }> }) {
  const { ref } = use(params); const [o, setO] = useState<any>(null);
  useEffect(() => { call(`/orders/${ref}/`).then((r) => r.ok && setO(r.data)); }, [ref]);
  if (!o) return <Page top={false}><p>Loading…</p></Page>;
  const waiting = o.status === "PENDING_PAYMENT";
  return (<Page top={false}><div className="empty">
    <AnimalCharacter character="yellow-dog" pose="happy-large" width={150} alt="A happy yellow dog" priority />
    <h1>{waiting ? "Almost there" : "Order placed"}</h1>
    <p>{waiting ? "Your order is waiting for payment." : "Your payment is confirmed. The kitchen will confirm your order next."}</p></div>
    <div className="card"><div className="row"><span className="muted">Order reference</span><strong>{o.reference}</strong></div>
      <div className="row"><span className="muted">For</span><strong>{o.shelter.name}</strong></div>
      <div className="row"><span className="muted">Food</span><span style={{ textAlign: "right" }}>{o.items.map((i: any) => `${i.quantity} × ${i.name}`).join(", ")}</span></div>
      <div className="row"><span className="muted">Total</span><strong>{inr(o.total_paise)}</strong></div>
      <div className="row"><span className="muted">How it gets there</span><span>{METHOD_LABEL[o.fulfillment_method]}</span></div></div>
    <p className="muted">We’ll show each step as it happens. We’ll tell you when the shelter confirms it received the food.</p>
    <Link className="btn" href={waiting ? `/pay/${ref}` : `/orders/${ref}`}>{waiting ? "Continue to payment" : "Track order"}</Link>
  </Page>);
}
