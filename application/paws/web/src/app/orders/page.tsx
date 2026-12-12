"use client";
import Link from "next/link";
import { useEffect, useState } from "react";
import { AnimalCharacter } from "@/components/AnimalCharacter";
import { Page } from "@/components/Page";
import { call } from "@/lib/client";
import { inr, STATUS_LABEL } from "@/lib/format";

export default function Orders() {
  const [rows, setRows] = useState<any[] | null | "login">(null);
  useEffect(() => { call("/orders/").then((r) => setRows(r.ok ? r.data : "login")); }, []);
  return (
    <Page>
      <h1 className="f-h1" style={{ margin: "8px 0 4px" }}>Your orders</h1>
      <p className="muted f-body" style={{ margin: "0 0 16px" }}>Every order moves from placed to paid, prepared, delivered, and finally shelter-confirmed.</p>
      {rows === null ? (
        <p className="muted">Loading…</p>
      ) : rows === "login" ? (
        <p>Please <Link href="/login?next=/orders" style={{ color: "var(--accent)", fontWeight: 700 }}>log in</Link> to see your orders.</p>
      ) : !rows.length ? (
        <div className="empty">
          <AnimalCharacter character="orange-dog" pose="sit-look-up" width={140} alt="An orange dog looking up" />
          <h2 className="f-h3" style={{ margin: 0 }}>No orders yet</h2>
          <p className="muted f-sm">Choose a shelter and send a bowl.</p>
          <Link className="btn inline" href="/explore">Find a shelter to support</Link>
        </div>
      ) : (
        <ul className="list">
          {rows.map((o) => (
            <li key={o.reference}>
              <Link className="card" href={`/orders/${o.reference}`} style={{ textDecoration: "none" }}>
                <div className="row">
                  <h3 className="f-title-lg" style={{ margin: 0 }}>{o.shelter}</h3>
                  <span className="price">{inr(o.total_paise)}</span>
                </div>
                <span className="muted f-sm">{o.reference} · {STATUS_LABEL[o.status] ?? o.status}</span>
              </Link>
            </li>
          ))}
        </ul>
      )}
    </Page>
  );
}
