"use client";
import Link from "next/link";
import { PortalPage } from "@/components/PortalPage";
import { useGet } from "@/lib/hooks";
import { STATUS_LABEL } from "@/lib/format";
function History() {
  const { data, loading } = useGet<any[]>("/shelter/orders/"); if (loading) return <p>Loading…</p>;
  const done = (data ?? []).filter((o) => o.shelter_receipt); const units = done.reduce((n, o) => n + o.shelter_receipt.lines.reduce((m: number, l: any) => m + l.received, 0), 0); const reports = done.filter((o) => o.feeding_report).length;
  return (<><h1>Support received</h1>
    <div className="cols three"><div className="card"><span className="muted">Orders received</span><strong style={{ fontSize: "var(--fs-h2)", color: "var(--accent)" }}>{done.length}</strong></div><div className="card"><span className="muted">Food units received</span><strong style={{ fontSize: "var(--fs-h2)", color: "var(--accent)" }}>{units}</strong></div><div className="card"><span className="muted">Updates shared</span><strong style={{ fontSize: "var(--fs-h2)", color: "var(--accent)" }}>{reports}</strong></div></div>
    {!done.length ? <p className="muted" style={{ marginTop: 12 }}>Confirmed deliveries will be listed here.</p> : <ul className="list">{done.map((o) => <li key={o.reference}><Link className="card" href={`/shelter/orders/${o.reference}`} style={{ textDecoration: "none" }}><div className="row"><h3>{o.reference}</h3><span className="muted">{new Date(o.events[0].at).toLocaleDateString("en-IN")}</span></div><span>{o.shelter_receipt.lines.map((l: any) => `${l.received} × ${l.item}`).join(", ")}</span><span className="muted">{STATUS_LABEL[o.status] ?? o.status}{o.shelter_receipt.has_discrepancy ? " · a problem was recorded" : ""}</span></Link></li>)}</ul>}</>);
}
export default function Page() { return <PortalPage kind="shelter">{() => <History />}</PortalPage>; }
