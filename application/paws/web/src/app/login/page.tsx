"use client";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { Suspense, useState } from "react";
import { Logo } from "@/components/Icons";
import { Page } from "@/components/Page";
import { useSession } from "@/components/SessionProvider";
import { call, safeNext } from "@/lib/client";

function Form() {
  const router = useRouter();
  const { refresh } = useSession();
  const next = safeNext(useSearchParams().get("next"));
  const [err, setErr] = useState("");
  const [busy, setBusy] = useState(false);

  async function submit(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault(); setBusy(true); setErr("");
    const f = new FormData(e.currentTarget);
    const r = await call<any>("/auth/login/", "POST", { username: f.get("username"), password: f.get("password") });
    setBusy(false);
    if (r.ok) {
      try { localStorage.setItem("sb-onboarded", "1"); } catch {}
      await refresh();
      router.push(next);
    } else setErr(r.status === 429 ? "Too many tries. Please wait a minute." : r.data?.message ?? "Something went wrong.");
  }

  return (
    <form onSubmit={submit} className="stack" style={{ marginTop: 16 }}>
      <h1 className="f-h1" style={{ margin: "0 0 4px" }}>Log in</h1>
      <p className="muted f-body" style={{ margin: 0 }}>Welcome back. Log in to order and track.</p>
      <label className="field"><span className="field-label">Username</span><input className="input" name="username" autoComplete="username" required /></label>
      <label className="field"><span className="field-label">Password</span><input className="input" name="password" type="password" autoComplete="current-password" required /></label>
      {err && <p className="err" role="alert">{err}</p>}
      <button className="btn" disabled={busy}>{busy ? "Please wait…" : "Log in"}</button>
      <p style={{ textAlign: "center", margin: 0 }}>
        <Link href="/forgot-password" style={{ fontWeight: 700, color: "var(--accent)" }}>Forgot your password?</Link>
      </p>
      <p style={{ textAlign: "center", margin: 0 }}>
        <Link href={`/register?next=${encodeURIComponent(next)}`} style={{ fontWeight: 700, color: "var(--accent)" }}>New here? Create an account</Link>
      </p>
      <p style={{ textAlign: "center", margin: "8px 0 0" }}>
        <Link href="/" className="muted f-sm">Partner or shelter? <strong style={{ color: "var(--primary)" }}>Register your shelter or kitchen</strong></Link>
      </p>
    </form>
  );
}

export default function Screen() {
  return (
    <Page bare top={false}>
      <div style={{ marginTop: 12 }}>
        <Link href="/" aria-label="SecondBowl home" style={{ textDecoration: "none" }}><Logo /></Link>
      </div>
      <Suspense><Form /></Suspense>
    </Page>
  );
}
