"use client";
import Link from "next/link";
import { useState } from "react";
import { BackBar } from "@/components/BackBar";
import { Page } from "@/components/Page";
import { useSession } from "@/components/SessionProvider";
import { call } from "@/lib/client";
import { useGet } from "@/lib/hooks";
import { METHOD_LABEL } from "@/lib/format";
function Resubmit({ id, onDone }: { id: number; onDone: () => void }) {
  const [err, setErr] = useState("");
  async function go(e: React.FormEvent<HTMLFormElement>) { e.preventDefault(); setErr(""); const f = new FormData(e.currentTarget); const r = await call<any>(`/provider-applications/${id}/resubmit/`, "POST", { name: f.get("name"), fssai_license: f.get("fssai") }); r.ok ? onDone() : setErr(r.data?.message ?? "Something went wrong."); }
  return <details><summary><strong>Fix it and send it again</strong></summary><form onSubmit={go} className="stack" style={{ marginTop: 8 }}><label className="field">Business name<input className="input" name="name" maxLength={120} /></label><label className="field">FSSAI licence number<input className="input" name="fssai" maxLength={40} /></label>{err && <p className="err" role="alert">{err}</p>}<button className="btn small">Send again</button></form></details>;
}
export default function ProviderApply() {
  const { me, refresh } = useSession(); const mine = useGet<any[]>("/provider/mine/"); const [err, setErr] = useState(""); const [busy, setBusy] = useState(false); const [sent, setSent] = useState(false);
  async function submit(e: React.FormEvent<HTMLFormElement>) { e.preventDefault(); setErr(""); const f = new FormData(e.currentTarget);
    setBusy(true); const r = await call<any>("/provider-applications/", "POST", { name: f.get("name"), fssai_license: f.get("fssai"), fulfillment_methods: f.getAll("m") }); setBusy(false); if (r.ok) { await refresh(); mine.reload(); setSent(true); } else setErr(r.data?.message ?? "Something went wrong."); }
  return (<Page top={false}><BackBar title="Register your kitchen" />
    {me === null ? <p>Please <Link href="/login?next=/provider/apply">log in</Link> first.</p> : <>
      {(mine.data ?? []).length > 0 && <><h2>Your kitchens</h2><ul className="list">{mine.data!.map((p) => <li key={p.id} className="card"><h3>{p.name}</h3><span className={`badge ${p.verification_status === "VERIFIED" ? "ok" : p.verification_status === "REJECTED" ? "bad" : "wait"}`}>{p.verification_status === "VERIFIED" ? "Verified" : p.verification_status === "REJECTED" ? "Not approved" : "Waiting for review"}</span><Link href="/provider">Open the kitchen portal</Link>{p.verification_status === "REJECTED" && <Resubmit id={p.id} onDone={() => { mine.reload(); refresh(); }} />}</li>)}</ul></>}
      {sent ? <p className="note" role="status">Application received. A SecondBowl admin will check your licence. Your food can be ordered only after your kitchen is verified and each listing is approved.</p> :
        <form onSubmit={submit} className="stack"><h1>Apply to supply food</h1>
          <label className="field">Business name<input className="input" name="name" required maxLength={120} /></label><label className="field">FSSAI licence number<input className="input" name="fssai" required maxLength={40} /></label>
          <fieldset style={{ border: 0, padding: 0 }} className="stack"><legend><strong>How can you get food to shelters?</strong></legend>{Object.entries(METHOD_LABEL).map(([k, l]) => <label key={k} className="radio"><input type="checkbox" name="m" value={k} defaultChecked={k !== "MANUAL"} />{l}</label>)}</fieldset>
          {err && <p className="err" role="alert">{err}</p>}<button className="btn" disabled={busy}>{busy ? "Sending…" : "Send application"}</button></form>}</>}</Page>);
}
