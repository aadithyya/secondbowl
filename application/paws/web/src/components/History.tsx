"use client";
import { useState } from "react";
import { usePaged } from "@/lib/hooks";
import { PagedControls } from "./PagedControls";
import { when } from "@/lib/format";
/** What happened to one record, from the audit log. Opens on demand so lists stay light. target looks like shelter:<slug>, provider:<id>, listing:<id>, asset:<id>, order:<ref>, user:<id>. */
export function History({ target }: { target: string }) {
  const [open, setOpen] = useState(false); const p = usePaged<any>(open ? "/admin/history/" : null, { target });
  return (<details onToggle={(e) => setOpen((e.target as HTMLDetailsElement).open)}><summary><strong>History</strong></summary>
    {open && <><ul className="list" style={{ gap: 6 }}>{p.rows.map((a, i) => <li key={i} className="muted">{when(a.at)} · {a.action} · {a.actor}{Object.keys(a.detail ?? {}).length ? ` · ${JSON.stringify(a.detail)}` : ""}</li>)}</ul>
      <PagedControls shown={p.rows.length} total={p.total} loading={p.loading} hasMore={p.hasMore} more={p.more} error={p.error} empty="Nothing recorded yet." /></>}</details>);
}
