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
    if (f.get("password") !== f.get("confirm")) { setBusy(false); return setErr("The two passwords don't match."); }
    const r = await call<any>("/auth/register/", "POST", {
      username: f.get("username"), email: f.get("email"), password: f.get("password"),
    });
    setBusy(false);
    if (r.ok) {
      try { localStorage.setItem("sb-onboarded", "1"); } catch {}
      await refresh();
      router.push(next || "/onboarding");
    } else setErr(r.status === 429 ? "Too many tries. Please wait a minute." : r.data?.message ?? "Something went wrong.");
  }

  return (
    <form onSubmit={submit} className="stack" style={{ marginTop: 16 }}>
      <h1 className="f-h1" style={{ margin: "0 0 4px" }}>Create an account</h1>
      <p className="muted f-body" style={{ margin: 0 }}>Join SecondBowl to feed a rescue shelter.</p>
      <label className="field"><span className="field-label">Username</span><input className="input" name="username" autoComplete="username" minLength={3} maxLength={30} required /></label>
      <label className="field"><span className="field-label">Email (optional)</span><input className="input" name="email" type="email" autoComplete="email" /></label>
      <label className="field"><span className="field-label">Password</span><input className="input" name="password" type="password" autoComplete="new-password" minLength={8} required /></label>
      <label className="field"><span className="field-label">Confirm password</span><input className="input" name="confirm" type="password" autoComplete="new-password" minLength={8} required /></label>
      {err && <p className="err" role="alert">{err}</p>}
      <button className="btn" disabled={busy}>{busy ? "Please wait…" : "Create account"}</button>
      <p style={{ textAlign: "center", margin: 0 }}>
        <Link href={`/login?next=${encodeURIComponent(next)}`} style={{ fontWeight: 700, color: "var(--accent)" }}>Already have an account? Log in</Link>
      </p>
      <p className="muted f-sm" style={{ textAlign: "center", margin: 0 }}>
        Registering a shelter or kitchen? <Link href="/shelter/apply" style={{ color: "var(--primary)", fontWeight: 700 }}>Shelter</Link> · <Link href="/provider/apply" style={{ color: "var(--primary)", fontWeight: 700 }}>Kitchen</Link>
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
