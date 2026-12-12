"use client";
import Link from "next/link";
import { useEffect, useState } from "react";
import { PortalPage } from "@/components/PortalPage";
import { call } from "@/lib/client";
import { METHOD_LABEL, STATUS_LABEL } from "@/lib/format";
type Act = [string, string, boolean?];
const actions = (o: any): Act[] => {
  const pickup = o.fulfillment_method === "SHELTER_PICKUP";
  return ({ PAID: [["Accept order", "PROVIDER_CONFIRMED"], ["Decline", "PROVIDER_REJECTED", true]], PROVIDER_CONFIRMED: [["Start preparing", "PREPARING"]],
    PREPARING: [[pickup ? "Ready for pickup" : "Mark dispatched", "FULFILLMENT_IN_PROGRESS"]], FULFILLMENT_IN_PROGRESS: [[pickup ? "Handed to the shelter" : "Mark delivered", "DELIVERED"]] } as Record<string, Act[]>)[o.status] ?? [];
};
function Orders() {
  const [rows, setRows] = useState<any[] | null>(null); const [err, setErr] = useState(""); const [busy, setBusy] = useState(""); const [confirm, setConfirm] = useState("");
  const load = () => call("/provider/orders/").then((r) => setRows(r.ok ? r.data : []));
  useEffect(() => { load(); }, []);
  async function go(ref: string, to: string) { setBusy(ref); setErr(""); const r = await call<any>(`/provider/orders/${ref}/advance/`, "POST", { to }); setBusy(""); setConfirm(""); if (r.ok) setRows((rows ?? []).map((o) => (o.reference === ref ? r.data : o))); else setErr(r.data?.message ?? "Something went wrong."); }
  return (<><h1>Orders</h1>{err && <p className="err" role="alert">{err}</p>}
    {rows === null ? <p>Loading…</p> : !rows.length ? <p className="muted">No paid orders yet.</p> : <ul className="list">{rows.map((o) => <li key={o.reference} className="card">
      <div className="row"><h3>{o.reference}</h3><span className="badge wait">{STATUS_LABEL[o.status] ?? o.status}</span></div>
      <div>{o.items.map((i: any) => <div key={i.id}>{i.quantity} × {i.name}</div>)}</div>
      <span className="muted">For {o.shelter.name} · {METHOD_LABEL[o.fulfillment_method]}</span>
      {o.delivery_to && <div className="note"><strong>Deliver to:</strong> {o.delivery_to.address}<br />Phone: {o.delivery_to.phone}</div>}
      {o.status === "DELIVERED" && <span className="muted">Waiting for the shelter to confirm receipt.</span>}
      {o.dispute && <div className="note"><strong>Problem reported:</strong> {o.dispute.category_label} · <Link href={`/disputes/${o.dispute.id}`}>open the conversation</Link></div>}
      <div className="row" style={{ justifyContent: "flex-start", flexWrap: "wrap" }}>{actions(o).map(([label, to, danger]) => confirm === `${o.reference}:${to}`
        ? <span key={to} className="row"><button className="btn small" disabled={busy === o.reference} onClick={() => go(o.reference, to)}>Yes, decline</button><button className="btn small ghost" onClick={() => setConfirm("")}>Keep</button></span>
        : <button key={to} className={`btn small${danger ? " ghost" : ""}`} disabled={busy === o.reference} onClick={() => (danger ? setConfirm(`${o.reference}:${to}`) : go(o.reference, to))}>{label}</button>)}</div>
    </li>)}</ul>}</>);
}
export default function ProviderHome() { return <PortalPage kind="provider">{() => <Orders />}</PortalPage>; }
