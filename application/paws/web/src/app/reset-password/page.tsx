"use client";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { Suspense, useState } from "react";
import { Page } from "@/components/Page";
import { call } from "@/lib/client";
function Form() {
  const sp = useSearchParams(); const [err, setErr] = useState(""); const [done, setDone] = useState(false); const [busy, setBusy] = useState(false);
  async function submit(e: React.FormEvent<HTMLFormElement>) { e.preventDefault(); setBusy(true); setErr(""); const r = await call<any>("/auth/password-reset/confirm/", "POST", { uid: sp.get("uid"), token: sp.get("token"), new_password: new FormData(e.currentTarget).get("pw") }); setBusy(false); r.ok ? setDone(true) : setErr(r.data?.message ?? "Something went wrong."); }
  if (done) return <div className="empty"><h1>Password changed</h1><Link className="btn inline" href="/login">Log in</Link></div>;
  return <form onSubmit={submit} className="stack" style={{ marginTop: 24 }}><h1>Choose a new password</h1><label className="field">New password<input className="input" name="pw" type="password" autoComplete="new-password" required /></label>{err && <p className="err" role="alert">{err}</p>}<button className="btn" disabled={busy}>{busy ? "Please wait…" : "Save password"}</button></form>;
}
export default function Reset() { return <Page bare top={false}><Suspense><Form /></Suspense></Page>; }
