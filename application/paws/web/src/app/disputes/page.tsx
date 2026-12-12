"use client";
import Link from "next/link";
import { useState } from "react";
import { BackBar } from "@/components/BackBar";
import { Page } from "@/components/Page";
import { PagedControls } from "@/components/PagedControls";
import { usePaged } from "@/lib/hooks";
import { DISPUTE_STATUS } from "@/lib/format";

// GET /disputes/ answers the paged envelope of every dispute this account can see
// (supporter's own, plus disputes on orders of any shelter or kitchen they belong to).
export default function Disputes() {
  const [tab, setTab] = useState("open");
  const { rows, total, loading, error: status, hasMore, more } = usePaged<any>("/disputes/", { status: tab });
  return (<Page top={false}><BackBar title="Problems and disputes" />
    {loading ? <p>Loading…</p> : status === 403 ? <p>Please <Link href="/login?next=/disputes">log in</Link> to see your reports.</p>
      : <><div className="chips" role="group" aria-label="Filter disputes">
          <button className="chip" aria-pressed={tab === "open"} onClick={() => setTab("open")}>Open</button>
          <button className="chip" aria-pressed={tab === "closed"} onClick={() => setTab("closed")}>Resolved</button>
          <button className="chip" aria-pressed={tab === "all"} onClick={() => setTab("all")}>All</button></div>
        {!rows.length ? <div className="empty"><h2>Nothing here</h2><p className="muted">When you report a problem with an order, the conversation appears here.</p></div>
          : <ul className="list grid">{rows.map((d: any) => <li key={d.id}><Link href={`/disputes/${d.id}`} className="card" style={{ textDecoration: "none" }}>
              <div className="row"><h3>{d.category_label}</h3><span className={`badge ${d.status === "RESOLVED" ? "ok" : "wait"}`}>{DISPUTE_STATUS[d.status] ?? d.status}</span></div>
              <span className="muted">Order {d.order} · {d.shelter} · from {d.provider} · reported by {d.opened_by_role}</span>
              <span className="muted">{d.message_count} message(s) · last update {new Date(d.updated_at).toLocaleString("en-IN")}</span></Link></li>)}</ul>}
        <PagedControls shown={rows.length} total={total} loading={loading} hasMore={hasMore} more={more} error={status} empty="Nothing here." /></>}</Page>);
}
