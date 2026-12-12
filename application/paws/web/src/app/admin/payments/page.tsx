"use client";
import Link from "next/link";
import { useState } from "react";
import { AdminPage } from "@/components/AdminPage";
import { PagedControls } from "@/components/PagedControls";
import { usePaged } from "@/lib/hooks";
import { inr } from "@/lib/format";
// The backend has four paged views on /admin/payments/?view=…:
//   stuck (default): orders waiting for payment for over 10 minutes, as order rows (reference, shelter, provider, supporter, method, total_paise, created_at)
//   failed: orders whose payment failed, same order rows
//   alerts: audit rows for webhook.bad_signature and payment.amount_mismatch (at, action, target, detail)
//   recent: Payment records (order, gateway, ref, amount_paise, at)
type View = "stuck" | "failed" | "alerts" | "recent";
const VIEWS: [View, string][] = [["stuck", "Stuck waiting for payment"], ["failed", "Failed"], ["alerts", "Webhook security alerts"], ["recent", "Recent payments"]];
function OrderRows({ rows }: { rows: any[] }) {
  if (!rows.length) return <p className="muted">None.</p>;
  return <ul className="list grid">{rows.map((o) => <li key={o.reference}><Link href={`/admin/orders/${o.reference}`} className="card" style={{ textDecoration: "none" }}><div className="row"><h3>{o.reference}</h3><span className="price">{inr(o.total_paise)}</span></div><span className="muted">{o.shelter} · from {o.provider} · by {o.supporter} · {new Date(o.created_at).toLocaleString("en-IN")}</span></Link></li>)}</ul>;
}
function Section({ view }: { view: View }) {
  const { rows, total, loading, error, hasMore, more } = usePaged<any>("/admin/payments/", { view });
  if (view === "recent")
    return (<>{!loading && !rows.length ? <p className="muted">None yet.</p> : <ul className="list grid">{rows.map((p: any) => <li key={p.ref} className="card"><dl className="kv"><dt>Order</dt><dd><Link href={`/admin/orders/${p.order}`}>{p.order}</Link></dd><dt>Gateway</dt><dd>{p.gateway}</dd><dt>Amount</dt><dd>{inr(p.amount_paise)}</dd><dt>Reference</dt><dd>{p.ref}</dd><dt>At</dt><dd>{new Date(p.at).toLocaleString("en-IN")}</dd></dl></li>)}</ul>}
      <PagedControls shown={rows.length} total={total} loading={loading} hasMore={hasMore} more={more} error={error} empty="None yet." /></>);
  if (view === "alerts")
    return (<>{!loading && !rows.length ? <p className="muted">None.</p> : <ul className="list">{rows.map((a: any) => <li key={`${a.at}-${a.action}-${a.target}`} className="card"><strong>{a.action === "webhook.bad_signature" ? "Callback with a bad signature" : "Amount did not match the order"}</strong><span className="muted">{new Date(a.at).toLocaleString("en-IN")} · {a.target}</span>{a.detail && Object.keys(a.detail).length > 0 && <code style={{ overflowWrap: "anywhere" }}>{JSON.stringify(a.detail)}</code>}</li>)}</ul>}
      <PagedControls shown={rows.length} total={total} loading={loading} hasMore={hasMore} more={more} error={error} empty="None." /></>);
  return (<><OrderRows rows={rows} /><PagedControls shown={rows.length} total={total} loading={loading} hasMore={hasMore} more={more} error={error} empty="None." /></>);
}
function Payments() {
  const [view, setView] = useState<View>("stuck");
  return (<><h1>Payments</h1><p className="note">Only the test gateway exists, so no real money has moved. A live gateway needs merchant credentials and its official documentation.</p>
    <div className="chips" role="group" aria-label="Choose a payment view">{VIEWS.map(([k, l]) => <button key={k} className="chip" aria-pressed={view === k} onClick={() => setView(k)}>{l}</button>)}</div>
    <h2>{VIEWS.find(([k]) => k === view)?.[1]}{view === "stuck" ? " (over 10 minutes)" : ""}</h2><Section view={view} /></>);
}
export default function Page() { return <AdminPage adminOnly>{() => <Payments />}</AdminPage>; }
