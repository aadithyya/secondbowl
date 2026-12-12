"use client";
import Link from "next/link";
import { useState } from "react";
import { Page } from "@/components/Page";
import { call } from "@/lib/client";
export default function Forgot() {
  const [done, setDone] = useState<null | boolean>(null); const [busy, setBusy] = useState(false);
  async function submit(e: React.FormEvent<HTMLFormElement>) { e.preventDefault(); setBusy(true); const r = await call<any>("/auth/password-reset/", "POST", { who: new FormData(e.currentTarget).get("who") }); setBusy(false); setDone(r.ok ? !!r.data?.email_enabled : false); }
  return (<Page bare top={false}><h1 style={{ marginTop: 24 }}>Reset your password</h1>
    {done === null ? <form onSubmit={submit} className="stack"><p className="muted" style={{ fontSize: "var(--fs-body)" }}>Enter your username or the email on your account.</p><label className="field">Username or email<input className="input" name="who" required /></label><button className="btn" disabled={busy}>{busy ? "Please wait…" : "Send reset link"}</button></form>
      : done ? <p className="note">If an account with an email address matches, a reset link is on its way. The link works for a limited time.</p>
      : <p className="note">Email isn’t set up on this service yet, so we can’t send reset links. Please contact the SecondBowl team to reset your password.</p>}
    <p style={{ textAlign: "center", marginTop: 16 }}><Link href="/login" style={{ fontWeight: 700, color: "var(--accent)" }}>Back to log in</Link></p></Page>);
}
