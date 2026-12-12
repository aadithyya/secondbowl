"use client";
import Link from "next/link";
import { Fragment } from "react";
import { AdminPage } from "@/components/AdminPage";
import { call } from "@/lib/client";
import { useGet } from "@/lib/hooks";
import { inr, STATUS_LABEL, when } from "@/lib/format";
const Q: [string, string, string, boolean][] = [["shelters", "Shelters to verify", "/admin/shelters", true], ["providers", "Kitchens to verify", "/admin/providers", true], ["change_requests", "Profile changes to review", "/admin/change-requests", true],
  ["food", "Food waiting for review", "/admin/food", false], ["media", "Photos waiting for review", "/admin/media", false], ["disputes", "Open disputes", "/admin/disputes", false], ["disputes_unassigned", "Disputes nobody has picked up", "/admin/disputes?assigned=none", false],
  ["orders_waiting_for_kitchen", "Paid, waiting for the kitchen", "/admin/orders?status=PAID", false], ["failed_payments", "Failed payments", "/admin/payments?view=failed", true], ["stuck_payments", "Payments stuck over 10 minutes", "/admin/payments?view=stuck", true],
  ["refunds_pending", "Refunds to pay out", "/admin/orders?status=REFUND_PENDING", false], ["receipt_problems", "Receipt problems reported", "/admin/orders?problem=1", false], ["failed_emails", "Emails that failed to send", "/admin/operations", true]];
const pct = (v: number | null) => (v == null ? "No data yet" : `${Math.round(v * 100)}%`);
function Overview({ isAdmin }: { isAdmin: boolean }) {
  const { data: d, loading, reload } = useGet<any>("/admin/overview/");
  if (loading) return <p>Loading…</p>; if (!d) return <p className="err" role="alert">Could not load the overview.</p>;
  const max = Math.max(1, ...d.series.map((s: any) => s.orders)), t = d.totals, fc = d.food_criteria;
  return (<><h1>Overview</h1>
    {!fc.signed_off ? <div className="err" role="alert"><strong>Food ordering is closed.</strong> The food-safety criteria have not been signed off by a qualified person, so no food can be ordered. Approvals given now are only provisional. <Link href="/admin/food">Open Food review</Link></div>
      : <p className="note">Food-safety criteria version <strong>{fc.version}</strong> signed off by {fc.signed_by_name} ({fc.qualification}).</p>}
    <h2>Needs attention</h2>
    <div className="cols three">{Q.filter(([, , , a]) => isAdmin || !a).map(([k, label, href]) => <Link key={k} href={href} className="card" style={{ textDecoration: "none" }}><span className="muted">{label}</span><strong style={{ fontSize: "var(--fs-h2)", color: d.queues[k] ? "var(--accent)" : "var(--primary)" }}>{d.queues[k]}</strong></Link>)}</div>
    <h2>Background jobs</h2>
    <ul className="list grid">{d.jobs.map((j: any) => <li key={j.name} className="card"><div className="row"><h3>{j.name.replaceAll("_", " ")}</h3><span className={`badge ${j.overdue ? "bad" : "ok"}`}>{j.overdue ? "Overdue" : "Running"}</span></div>
      <span className="muted">Last run: {j.last_run ? when(j.last_run) : "never"} · {j.status}{j.detail ? ` · ${j.detail}` : ""}</span>
      {isAdmin && <button className="btn small ghost" onClick={async () => { await call(`/admin/jobs/${j.name}/run/`, "POST"); reload(); }}>Run now</button>}</li>)}</ul>
    {d.jobs.some((j: any) => j.overdue) && <p className="note">A job is overdue. The worker (<code>python manage.py run_jobs --loop</code>) may not be running, so unpaid orders won’t expire and emails won’t send.</p>}
    <h2>Platform totals</h2>
    <div className="cols three">
      <div className="card"><span className="muted">Orders paid</span><strong style={{ fontSize: "var(--fs-h2)" }}>{t.orders_paid}</strong><span className="muted">{inr(t.paid_value_paise)} in total</span></div>
      <div className="card"><span className="muted">Shelter receipts confirmed</span><strong style={{ fontSize: "var(--fs-h2)" }}>{t.receipts_confirmed}</strong><span className="muted">{pct(t.receipt_rate)} of delivered orders</span></div>
      <div className="card"><span className="muted">Feeding reports</span><strong style={{ fontSize: "var(--fs-h2)" }}>{t.feeding_reports}</strong><span className="muted">{pct(t.report_rate)} of receipts</span></div></div>
    <div className="card" style={{ marginTop: 12 }}><span className="muted">Average time from payment to delivery</span><strong>{t.avg_hours_paid_to_delivered == null ? "No data yet" : `${t.avg_hours_paid_to_delivered} hours`}</strong></div>
    <h2>Paid orders, last 14 days</h2>
    <div className="card"><div className="bars" role="img" aria-label={d.series.map((s: any) => `${s.day}: ${s.orders}`).join(", ")}>{d.series.map((s: any) => <span key={s.day} style={{ height: `${(s.orders / max) * 100}%` }} title={`${s.day}: ${s.orders}`} />)}</div><span className="muted">Busiest day: {Math.max(0, ...d.series.map((s: any) => s.orders))} orders</span></div>
    <h2>Orders by status</h2>
    <div className="card"><dl className="kv">{Object.entries(d.by_status).map(([k, v]) => <Fragment key={k}><dt>{STATUS_LABEL[k] ?? k}</dt><dd>{String(v)}</dd></Fragment>)}</dl></div></>);
}
export default function AdminHome() { return <AdminPage>{({ isAdmin }) => <Overview isAdmin={isAdmin} />}</AdminPage>; }
