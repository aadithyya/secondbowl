"use client";
import Link from "next/link";
import { use, useCallback, useEffect, useState } from "react";
import { BackBar } from "@/components/BackBar";
import { Page } from "@/components/Page";
import { MessageForm } from "@/components/DisputeMessageForm";
import { call } from "@/lib/client";
import { DISPUTE_STATUS } from "@/lib/format";

// GET /disputes/<id>/ answers the full detail for anyone who is part of the order
// (supporter, shelter member, kitchen member): messages, history, actions, can_reply.
// POST /disputes/<id>/messages/ adds a message, optionally with up to 3 photos.
export default function DisputeThread({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const [d, setD] = useState<any>(null); const [state, setState] = useState<"loading" | "ok" | "login" | "missing">("loading");
  const [busy, setBusy] = useState(false);
  const load = useCallback(async () => {
    const r = await call<any>(`/disputes/${id}/`);
    if (r.ok) { setD(r.data); setState("ok"); } else setState(r.status === 403 ? "login" : "missing");
  }, [id]);
  useEffect(() => { load(); }, [load]);
  if (state === "loading") return <Page top={false}><p>Loading…</p></Page>;
  if (state === "login") return <Page top={false}><p>Please <Link href={`/login?next=/disputes/${id}`}>log in</Link> to see this report.</p></Page>;
  if (state === "missing" || !d) return <Page top={false}><p>We couldn’t find that report.</p></Page>;
  return (<Page top={false}><BackBar title="Problem report" />
    <h1 style={{ marginBottom: 2 }}>{d.category_label}</h1>
    <p><span className={`badge ${d.status === "RESOLVED" ? "ok" : "wait"}`}>{DISPUTE_STATUS[d.status] ?? d.status}</span></p>
    <p className="muted">Order <Link href={`/orders/${d.order}`}>{d.order}</Link> · {d.shelter} · from {d.provider} · reported by {d.opened_by_role}</p>
    {d.resolution && <div className="card"><h3>How it was resolved</h3><span>{d.resolution === "REFUND" ? "A refund was decided." : "Closed without a refund."}</span><span>{d.resolution_reason}</span>
      {d.actions?.map((a: any, i: number) => <span key={i} className="muted">{a.label}{a.amount_paise ? ` (${(a.amount_paise / 100).toLocaleString("en-IN", { style: "currency", currency: "INR" })})` : ""}{a.notes ? `: ${a.notes}` : ""}</span>)}</div>}
    <h2>Conversation</h2>
    <ul className="list">{(d.messages ?? []).map((m: any) => <li key={m.id} className={`card${m.mine ? " unread" : ""}`}>
      <div className="row"><strong>{m.role}</strong><span className="muted">{new Date(m.at).toLocaleString("en-IN")}</span></div>
      <span style={{ whiteSpace: "pre-wrap" }}>{m.body}</span>
      {m.files?.length > 0 && <div className="photos">{m.files.map((f: any, i: number) => <img key={i} src={f.thumb ?? f.url} alt="Photo attached to this message" loading="lazy" />)}</div>}
    </li>)}</ul>
    {d.can_reply ? <MessageForm path={`/disputes/${id}/messages/`} onSent={(x) => setD(x)} busy={busy} setBusy={setBusy} placeholder="Add to the conversation" />
      : <p className="muted">This report is closed. Open a new one from the order page if the problem continues.</p>}
    <p style={{ marginTop: 16 }}><button className="btn ghost" onClick={load}>Refresh</button></p></Page>);
}
