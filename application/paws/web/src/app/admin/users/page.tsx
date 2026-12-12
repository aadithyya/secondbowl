"use client";
import { useState } from "react";
import { AdminPage } from "@/components/AdminPage";
import { PagedControls } from "@/components/PagedControls";
import { call } from "@/lib/client";
import { useGet, usePaged } from "@/lib/hooks";
function Deletions() {
  // The backend returns a plain list for pending deletion requests (not paged).
  const { data, loading, reload } = useGet<any[]>("/admin/deletion-requests/");
  const [err, setErr] = useState("");
  if (loading) return null;
  if (!data?.length) return null;
  return (<><h2>Account deletion requests</h2><p className="muted">Processing removes the person’s name, email, saved shelters and notifications. Their orders stay for financial records.</p>{err && <p className="err" role="alert">{err}</p>}
    <ul className="list grid">{data.map((d) => <li key={d.id} className="card"><h3>{d.username}</h3><span className="muted">{new Date(d.at).toLocaleString("en-IN")}{d.note ? ` · ${d.note}` : ""}</span>
      <button className="btn small" onClick={async () => { setErr(""); const r = await call<any>(`/admin/deletion-requests/${d.id}/process/`, "POST"); r.ok ? reload() : setErr(r.data?.message ?? "Something went wrong."); }}>Anonymise account</button></li>)}</ul></>);
}
function Users() {
  const [q, setQ] = useState(""); const [applied, setApplied] = useState("");
  const [role, setRole] = useState(""); const [active, setActive] = useState("");
  // /admin/users/ answers the standard paged envelope { results, total, offset, limit, next_offset }.
  const { rows, total, loading, error, hasMore, more, setRows } = usePaged<any>("/admin/users/",
    { q: applied, role, active });
  const [err, setErr] = useState(""); const [slug, setSlug] = useState<Record<number, string>>({}); const [kid, setKid] = useState<Record<number, string>>({});
  async function act(id: number, path: string, body: any) { setErr(""); const r = await call<any>(`/admin/users/${id}/${path}/`, "POST", body); if (r.ok) { setRows((rs) => rs.map((u) => (u.id === id ? r.data : u))); } else setErr(r.data?.message ?? "Something went wrong."); }
  return (<><h1>Users</h1><Deletions /><p className="muted">Give people the operations role, link accounts to shelters and kitchens, or deactivate accounts. Every change is written to the audit log. Only a superuser can change the admin role.</p>
    <form className="row" onSubmit={(e) => { e.preventDefault(); setApplied(q.trim()); }}><input className="input" placeholder="Search username or email" value={q} onChange={(e) => setQ(e.target.value)} aria-label="Search users" />
      <select className="input" value={role} onChange={(e) => setRole(e.target.value)} aria-label="Filter by role" style={{ width: "auto" }}>
        <option value="">All roles</option><option value="admin">Admin</option><option value="operations">Operations</option><option value="shelter">Shelter</option><option value="kitchen">Kitchen</option></select>
      <select className="input" value={active} onChange={(e) => setActive(e.target.value)} aria-label="Filter by active state" style={{ width: "auto" }}>
        <option value="">All accounts</option><option value="1">Active</option><option value="0">Deactivated</option></select>
      <button className="btn small">Search</button></form>
    {err && <p className="err" role="alert" style={{ marginTop: 10 }}>{err}</p>}
    {loading ? <p>Loading…</p> : !rows.length ? <p className="muted">No users found.</p> : <ul className="list grid">{rows.map((u: any) => { const ops = u.roles.includes("operations"), adm = u.roles.includes("admin"); return (<li key={u.id} className="card">
      <div className="row"><h3>{u.username}</h3>{!u.is_active && <span className="badge bad">Deactivated</span>}</div><span className="muted">{u.email || "No email"}{u.is_superuser ? " · superuser" : ""}</span>
      <span>{[adm && "Admin", ops && "Operations"].filter(Boolean).join(", ") || "Supporter"}</span>
      <span className="muted">Shelters: {u.shelters.join(", ") || "none"} · Kitchens: {u.providers.map((p: any) => `${p.name} (#${p.id})`).join(", ") || "none"}</span>
      <div className="row" style={{ justifyContent: "flex-start", flexWrap: "wrap" }}>
        <button className="btn small ghost" onClick={() => act(u.id, "roles", { role: "operations", action: ops ? "remove" : "add" })}>{ops ? "Remove operations" : "Make operations"}</button>
        <button className="btn small ghost" onClick={() => act(u.id, "roles", { role: "admin", action: adm ? "remove" : "add" })}>{adm ? "Remove admin" : "Make admin"}</button>
        <button className="btn small ghost" onClick={() => act(u.id, "active", { active: !u.is_active })}>{u.is_active ? "Deactivate" : "Reactivate"}</button></div>
      <div className="row"><input className="input" placeholder="Shelter slug" aria-label={`Shelter slug for ${u.username}`} value={slug[u.id] ?? ""} onChange={(e) => setSlug({ ...slug, [u.id]: e.target.value })} />
        <button className="btn small" onClick={() => act(u.id, "links", { action: "add", shelter_slug: slug[u.id] })}>Link</button><button className="btn small ghost" onClick={() => act(u.id, "links", { action: "remove", shelter_slug: slug[u.id] })}>Unlink</button></div>
      <div className="row"><input className="input" placeholder="Kitchen id" inputMode="numeric" aria-label={`Kitchen id for ${u.username}`} value={kid[u.id] ?? ""} onChange={(e) => setKid({ ...kid, [u.id]: e.target.value })} />
        <button className="btn small" onClick={() => act(u.id, "links", { action: "add", provider_id: Number(kid[u.id]) })}>Link</button><button className="btn small ghost" onClick={() => act(u.id, "links", { action: "remove", provider_id: Number(kid[u.id]) })}>Unlink</button></div>
    </li>); })}</ul>}
    <PagedControls shown={rows.length} total={total} loading={loading} hasMore={hasMore} more={more} error={error} empty="No users found." /></>);
}
export default function Page() { return <AdminPage adminOnly>{() => <Users />}</AdminPage>; }
