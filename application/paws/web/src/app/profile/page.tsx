"use client";
import Link from "next/link";
import { useState } from "react";
import { BackBar } from "@/components/BackBar";
import { Arrow, Bell, Heart, Receipt, User } from "@/components/Icons";
import { Page } from "@/components/Page";
import { useSession } from "@/components/SessionProvider";
import { call } from "@/lib/client";
import { useGet } from "@/lib/hooks";
const Row = ({ href, icon, children }: { href: string; icon?: React.ReactNode; children: React.ReactNode }) => <Link href={href}><span>{icon}{children}</span><Arrow width={18} height={18} /></Link>;
const ic = { width: 18, height: 18, style: { verticalAlign: "-3px", marginRight: 10 } } as const;
export default function Profile() {
  const { me, refresh } = useSession(); const acct = useGet<any>(me ? "/auth/me/" : null); const [msg, setMsg] = useState(""); const [err, setErr] = useState("");
  async function saveEmail(e: React.FormEvent<HTMLFormElement>) { e.preventDefault(); setMsg(""); setErr(""); const r = await call<any>("/auth/me/", "PATCH", { email: new FormData(e.currentTarget).get("email") }); if (r.ok) { setMsg("Saved."); await refresh(); acct.reload(); } else setErr(r.data?.message ?? "Something went wrong."); }
  const prefs = useGet<any>(me ? "/me/settings/" : null); const del = useGet<any>(me ? "/me/delete-request/" : null); const [note, setNote] = useState(""); const [delMsg, setDelMsg] = useState(""); const [askDel, setAskDel] = useState(false);
  async function toggleEmail(v: boolean) { const r = await call<any>("/me/settings/", "PATCH", { email_notifications: v }); if (r.ok) prefs.reload(); }
  async function requestDeletion() { setDelMsg(""); const r = await call<any>("/me/delete-request/", "POST", { note }); if (r.ok) { del.reload(); setAskDel(false); } else setDelMsg(r.data?.message ?? "Something went wrong."); }
  const staff = me && (me.roles.includes("admin") || me.roles.includes("operations"));
  return (<Page top={false}><BackBar title="Profile" />
    {me === undefined ? <p>Loading…</p> : me === null ? <div className="card"><h3>You’re not logged in</h3><Link className="btn" href="/login?next=/profile">Log in</Link><Link className="btn ghost" href="/register">Create account</Link></div>
      : <><div className="card" style={{ gridTemplateColumns: "56px 1fr", alignItems: "center" }}><span className="profile-avatar" style={{ width: 56, height: 56, fontSize: "1.5rem" }}>{me.username[0].toUpperCase()}</span><div><h3>{me.username}</h3><span className="muted">{[staff && (me.roles.includes("admin") ? "Admin" : "Operations"), me.shelters.length > 0 && "Shelter", me.providers.length > 0 && "Kitchen"].filter(Boolean).join(" · ") || "Supporter account"}</span></div></div>
        <form onSubmit={saveEmail} className="card" style={{ marginTop: 12 }}><h3>Account information</h3>
          <label className="field">Email (optional)<input key={acct.data?.email} className="input" name="email" type="email" autoComplete="email" defaultValue={acct.data?.email ?? ""} /></label>
          <span className="muted">Used only for password resets and notifications once email is switched on. Not verified yet.</span>
          {err && <p className="err" role="alert">{err}</p>}{msg && <p className="note" role="status">{msg}</p>}<button className="btn small">Save</button></form>
        <div className="card" style={{ marginTop: 12 }}><h3>Notifications and your data</h3>
          <label className="radio"><input type="checkbox" checked={prefs.data?.email_notifications ?? true} onChange={(e) => toggleEmail(e.target.checked)} />Email me about my orders</label>
          <Link className="btn ghost small" href="/notifications/preferences">Choose what we notify you about</Link><span className="muted">Email isn’t switched on yet. You’ll see notifications in the app.</span>
          <a className="btn ghost small" href="/api/v1/me/export/" download>Download my data</a>
          {del.data?.pending ? <p className="note">Your deletion request is waiting for a SecondBowl admin.</p> : askDel ? <div className="note" role="alert">Ask us to delete your account? We remove your name, email and saved shelters. Your orders are kept for financial records. You can’t log in afterwards.
            <label className="field" style={{ marginTop: 8 }}>Anything we should know? (optional)<input className="input" value={note} maxLength={300} onChange={(e) => setNote(e.target.value)} /></label>{delMsg && <p className="err">{delMsg}</p>}
            <div className="row" style={{ marginTop: 8 }}><button className="btn small" onClick={requestDeletion}>Yes, request deletion</button><button className="btn small ghost" onClick={() => setAskDel(false)}>Keep my account</button></div></div>
            : <button className="btn ghost small" onClick={() => setAskDel(true)}>Request account deletion</button>}</div>
        <nav className="menu" aria-label="Account" style={{ marginTop: 12 }}>
          {staff && <Row href="/admin">Admin area</Row>}
          {me.shelters.length > 0 ? <Row href="/shelter">Shelter portal</Row> : <Row href="/shelter/apply">Register your shelter</Row>}
          {me.providers.length > 0 ? <Row href="/provider">Kitchen portal</Row> : <Row href="/provider/apply">Register your kitchen</Row>}
          <Row href="/notifications" icon={<Bell {...ic} />}>Notifications</Row><Row href="/saved" icon={<Heart {...ic} />}>Saved shelters</Row><Row href="/orders" icon={<Receipt {...ic} />}>Order history</Row>
          <Row href="/profile/password" icon={<User {...ic} />}>Change password</Row><Row href="/privacy">Privacy</Row>
          <button onClick={async () => { await call("/auth/logout/", "POST"); location.href = "/"; }}>Log out</button></nav></>}
  </Page>);
}
