"use client";
import Link from "next/link";
import { useState } from "react";
import { BackBar } from "@/components/BackBar";
import { Page } from "@/components/Page";
import { call } from "@/lib/client";
import { useGet } from "@/lib/hooks";
import { CATEGORIES } from "@/lib/notifications";

// GET /notifications/preferences/ answers { email_available, categories: [{ key, label, in_app, email }] }.
// PUT takes { preferences: [{ category, in_app, email }] } with known category keys only.
export default function NotificationPreferences() {
  const { data, loading, status, setData } = useGet<any>("/notifications/preferences/");
  const [err, setErr] = useState(""); const [msg, setMsg] = useState(""); const [busy, setBusy] = useState(false);
  async function save(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault(); setBusy(true); setErr(""); setMsg("");
    const f = new FormData(e.currentTarget);
    const preferences = Object.keys(CATEGORIES).map((k) => ({ category: k, in_app: f.get(`in_app_${k}`) === "on", email: f.get(`email_${k}`) === "on" }));
    const r = await call<any>("/notifications/preferences/", "PUT", { preferences });
    setBusy(false);
    if (r.ok) { setData(r.data); setMsg("Preferences saved."); } else setErr(r.data?.message ?? "Something went wrong.");
  }
  return (<Page top={false}><BackBar title="Notification preferences" />
    {loading ? <p>Loading…</p> : status === 403 ? <p>Please <Link href="/login?next=/notifications/preferences">log in</Link> to see your preferences.</p>
      : <form onSubmit={save} className="stack" style={{ maxWidth: 640 }}>
        <p className="muted">Choose what SecondBowl tells you about, in the app and by email. Email is {data?.email_available ? "switched on for your account" : "not switched on yet; the email choices will matter once it is"}.</p>
        <ul className="list">{(data?.categories ?? []).map((c: any) => <li key={c.key} className="card">
          <div className="row"><strong>{c.label}</strong></div>
          <div className="row" style={{ justifyContent: "flex-start", flexWrap: "wrap" }}>
            <label className="radio"><input type="checkbox" name={`in_app_${c.key}`} defaultChecked={c.in_app} /> In the app</label>
            <label className="radio"><input type="checkbox" name={`email_${c.key}`} defaultChecked={c.email} /> By email</label>
          </div></li>)}</ul>
        {err && <p className="err" role="alert">{err}</p>}{msg && <p className="note" role="status">{msg}</p>}
        <button className="btn" disabled={busy}>{busy ? "Saving…" : "Save preferences"}</button></form>}</Page>);
}
