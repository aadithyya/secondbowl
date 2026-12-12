"use client";
import { useState } from "react";
import { BackBar } from "@/components/BackBar";
import { Page } from "@/components/Page";
import { call } from "@/lib/client";
export default function ChangePassword() {
  const [err, setErr] = useState(""); const [done, setDone] = useState(false); const [busy, setBusy] = useState(false);
  async function submit(e: React.FormEvent<HTMLFormElement>) { e.preventDefault(); setBusy(true); setErr(""); const f = new FormData(e.currentTarget);
    const r = await call<any>("/auth/change-password/", "POST", { old_password: f.get("old"), new_password: f.get("new") }); setBusy(false); r.ok ? setDone(true) : setErr(r.data?.message ?? "Something went wrong."); }
  return (<Page top={false}><BackBar title="Security" />
    {done ? <div className="empty"><h1>Password changed</h1><p className="muted">You stay logged in on this device.</p></div> :
      <form onSubmit={submit} className="stack"><h1>Change password</h1>
        <label className="field">Current password<input className="input" name="old" type="password" autoComplete="current-password" required /></label>
        <label className="field">New password<input className="input" name="new" type="password" autoComplete="new-password" required /></label>
        {err && <p className="err" role="alert">{err}</p>}<button className="btn" disabled={busy}>{busy ? "Please wait…" : "Save new password"}</button></form>}
  </Page>);
}
