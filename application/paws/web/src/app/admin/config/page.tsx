"use client";
import { useEffect, useState } from "react";
import { AdminPage } from "@/components/AdminPage";
import { call } from "@/lib/client";
import { useGet } from "@/lib/hooks";
import { inr, METHOD_LABEL } from "@/lib/format";
function Form() {
  const { data, loading, setData } = useGet<any>("/admin/config/"); const [fees, setFees] = useState<Record<string, string>>({}); const [tax, setTax] = useState(""); const [mins, setMins] = useState(""); const [msg, setMsg] = useState(""); const [err, setErr] = useState("");
  useEffect(() => { if (data) { setFees(Object.fromEntries(Object.entries(data.config.fulfillment_fees_paise).map(([k, v]) => [k, String((v as number) / 100)]))); setTax(String(data.config.tax_rate_percent)); setMins(String(data.config.unpaid_order_minutes)); } }, [data]);
  async function save(e: React.FormEvent) { e.preventDefault(); setErr(""); setMsg("");
    const r = await call<any>("/admin/config/", "PUT", { fulfillment_fees_paise: Object.fromEntries(Object.entries(fees).map(([k, v]) => [k, Math.round(Number(v) * 100)])), tax_rate_percent: Number(tax), unpaid_order_minutes: Number(mins) });
    if (r.ok) { setData(r.data); setMsg("Saved. New orders use these values straight away."); } else setErr(r.data?.message ?? "Something went wrong."); }
  if (loading || !data) return <p>Loading…</p>;
  return (<><h1>Platform settings</h1><p className="muted">Changes apply to new orders only. Orders already placed keep the prices they were created with.</p>
    <form onSubmit={save} className="card">
      <h3>Fulfilment charges (₹)</h3>{Object.keys(fees).map((k) => <label key={k} className="field">{METHOD_LABEL[k] ?? k}<input className="input" type="number" min="0" step="0.5" value={fees[k]} onChange={(e) => setFees({ ...fees, [k]: e.target.value })} /><span className="muted">Default {inr(data.defaults.fulfillment_fees_paise[k])}</span></label>)}
      <h3>Tax</h3><label className="field">Tax rate (%)<input className="input" type="number" min="0" max="28" step="1" value={tax} onChange={(e) => setTax(e.target.value)} /></label><p className="note">Tax rules differ by case. Get professional advice before you change this from 0.</p>
      <h3>Unpaid orders</h3><label className="field">Cancel unpaid orders after (minutes)<input className="input" type="number" min="5" max="1440" value={mins} onChange={(e) => setMins(e.target.value)} /></label>
      {err && <p className="err" role="alert">{err}</p>}{msg && <p className="note" role="status">{msg}</p>}<button className="btn">Save settings</button></form></>);
}
export default function Page() { return <AdminPage adminOnly>{() => <Form />}</AdminPage>; }
