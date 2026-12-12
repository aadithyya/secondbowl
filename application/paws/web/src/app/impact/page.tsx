"use client";
import Link from "next/link";
import { useEffect, useState } from "react";
import { Page } from "@/components/Page";
import { call } from "@/lib/client";

export default function Impact() {
  const [d, setD] = useState<any>(null);
  const [login, setLogin] = useState(false);
  useEffect(() => { call("/me/impact/").then((r) => (r.ok ? setD(r.data) : setLogin(true))); }, []);
  const rows: [string, number][] = d
    ? [
        ["Orders paid", d.orders_paid],
        ["Shelter receipts confirmed", d.confirmed_receipts],
        ["Shelters supported", d.shelters_supported],
        ["Food units received", d.units_received],
        ["Feeding updates shared", d.feeding_reports],
      ]
    : [];
  return (
    <Page>
      <h1 className="f-h1" style={{ margin: "8px 0 4px" }}>Your impact</h1>
      <p className="muted f-body" style={{ margin: "0 0 16px" }}>Only what shelters have confirmed is counted. A kitchen's delivery mark never counts here on its own.</p>
      {login ? (
        <p>Please <Link href="/login?next=/impact" style={{ color: "var(--accent)", fontWeight: 700 }}>log in</Link> to see your impact.</p>
      ) : !d ? (
        <p className="muted">Loading…</p>
      ) : (
        <ul className="list">
          {rows.map(([k, v]) => (
            <li key={k} className="card stat"><span className="f-body">{k}</span><strong>{v}</strong></li>
          ))}
        </ul>
      )}
    </Page>
  );
}
