"use client";
import Link from "next/link";
import { useEffect, useState } from "react";
import { PortalPage } from "@/components/PortalPage";
import { call } from "@/lib/client";
import { STATUS_LABEL } from "@/lib/format";
const ACTION: Record<string, string> = { DELIVERED: "Confirm receipt", SHELTER_RECEIVED: "Share an update (optional)" };
function Orders() {
  const [rows, setRows] = useState<any[] | null>(null); const [all, setAll] = useState(false); const [shelters, setShelters] = useState<any[]>([]);
  useEffect(() => { call("/shelter/orders/").then((r) => setRows(r.ok ? r.data : [])); call("/shelter/mine/").then((r) => r.ok && setShelters(r.data)); }, []);
  const need = (rows ?? []).filter((o) => ACTION[o.status]); const shown = all ? rows ?? [] : need;
  return (<><h1>Incoming orders</h1>
    {shelters.filter((s) => s.verification_status !== "VERIFIED").map((s) => <p key={s.slug} className="note">{s.name} is {s.verification_status === "PENDING" ? "waiting for verification" : "not verified"}. It won’t appear to supporters until it is.</p>)}
    <div className="chips" role="group" aria-label="Filter orders" style={{ margin: "8px 0" }}><button className="chip" aria-pressed={!all} onClick={() => setAll(false)}>Needs action ({need.length})</button><button className="chip" aria-pressed={all} onClick={() => setAll(true)}>All orders ({rows?.length ?? 0})</button></div>
    {rows === null ? <p>Loading…</p> : !shown.length ? <p className="muted">{all ? "No orders yet." : "Nothing needs your action right now."}</p>
      : <ul className="list">{shown.map((o) => <li key={o.reference}><Link className="card" href={`/shelter/orders/${o.reference}`} style={{ textDecoration: "none" }}>
        <div className="row"><h3>{o.reference}</h3>{ACTION[o.status] && <span className="badge wait">{ACTION[o.status]}</span>}</div>
        <span>{o.items.map((i: any) => `${i.quantity} × ${i.name}`).join(", ")}</span><span className="muted">{o.shelter.name} · from {o.provider} · {STATUS_LABEL[o.status] ?? o.status}</span></Link></li>)}</ul>}</>);
}
export default function ShelterHome() { return <PortalPage kind="shelter">{() => <Orders />}</PortalPage>; }
