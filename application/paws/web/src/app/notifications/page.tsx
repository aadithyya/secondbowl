"use client";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { BackBar } from "@/components/BackBar";
import { Page } from "@/components/Page";
import { PagedControls } from "@/components/PagedControls";
import { call } from "@/lib/client";
import { useGet, usePaged } from "@/lib/hooks";
import { CATEGORIES } from "@/lib/notifications";

// GET /notifications/ answers the paged envelope with extra fields: { results, total, offset, limit, next_offset, unread, categories }.
export default function Notifications() {
  const router = useRouter();
  const [filter, setFilter] = useState(""); const [category, setCategory] = useState("");
  const { rows, total, loading, error: status, envelope: data, hasMore, more, reload } = usePaged<any>("/notifications/", { filter, category });
  const error = status;
  const unread = data?.unread ?? 0;   // the server counts every unread notification, not just this page
  const open = async (n: any) => { if (!n.read) await call("/notifications/read/", "POST", { ids: [n.id] }); if (n.link) router.push(n.link); else reload(); };
  return (<Page top={false}><BackBar title="Notifications" />
    {loading ? <p>Loading…</p> : status === 403 ? <p>Please <Link href="/login?next=/notifications">log in</Link> to see notifications.</p>
      : error ? <p className="err" role="alert">Notifications could not be loaded. Please try again.</p>
      : <><p className="muted">{unread > 0 ? `${unread} unread` : "All caught up"}{data?.categories ? " · " + Object.entries(data.categories as Record<string, string>).map(([k, v]) => v).join(", ") : ""}</p>
        <div className="chips" role="group" aria-label="Filter notifications">
          <button className="chip" aria-pressed={filter === ""} onClick={() => setFilter("")}>All</button>
          <button className="chip" aria-pressed={filter === "unread"} onClick={() => setFilter("unread")}>Unread</button>
          {Object.entries(data?.categories ?? {}).map(([k, label]) => <button key={k} className="chip" aria-pressed={category === k} onClick={() => setCategory(category === k ? "" : k)}>{label as string}</button>)}
        </div>
        <p style={{ textAlign: "right" }}><button className="chip" onClick={async () => { await call("/notifications/read/", "POST", { all: true }); reload(); }}>Mark all as read</button></p>
        {!rows.length ? <div className="empty"><h2>Nothing yet</h2><p className="muted">We’ll tell you here when an order moves, and the shelter confirms it arrived.</p></div>
          : <ul className="list">{rows.map((n: any) => <li key={n.id}><button className={`card${n.read ? "" : " unread"}`} onClick={() => open(n)} style={{ textAlign: "left", width: "100%", font: "inherit", cursor: "pointer" }}><strong>{n.title}</strong><span>{n.body}</span><span className="muted">{CATEGORIES[n.category] ?? n.category} · {new Date(n.at).toLocaleString("en-IN")}</span></button></li>)}</ul>}
        <PagedControls shown={rows.length} total={total} loading={loading} hasMore={hasMore} more={more} error={error} empty="Nothing yet." /></>}
    <p style={{ marginTop: 16 }}><Link href="/notifications/preferences">Email and in-app preferences</Link></p></Page>);
}
