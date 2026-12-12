"use client";
import { AdminPage } from "@/components/AdminPage";
import { useGet } from "@/lib/hooks";
import { METHOD_LABEL } from "@/lib/format";
function View() {
  const { data: d, loading } = useGet<any>("/admin/integrations/"); if (loading) return <p>Loading…</p>; if (!d) return <p className="err">Could not load.</p>;
  return (<><h1>Provider integrations</h1><p className="note">Only manual fulfilment is connected to orders. Kitchens run their own menus and update their own orders in the kitchen portal. No outside delivery or food service is integrated.</p>
    <h2>Adapters in the code</h2><ul className="list grid">{d.adapters.map((a: any) => <li key={a.key} className="card"><h3>{a.label}</h3><span className={`badge ${a.connected_to_orders ? "ok" : "wait"}`}>{a.connected_to_orders ? "Used for orders" : a.mock ? "Development only" : "Not used"}</span><span className="muted">{a.capabilities.length ? a.capabilities.join(" · ") : "No capabilities. Placeholder for tests."}</span></li>)}</ul>
    <h2>Possible future partners</h2><ul className="list grid">{d.planned.map((p: any) => <li key={p.key} className="card"><h3>{p.label}</h3><span className="badge bad">Not connected</span><span className="muted">{p.note}</span></li>)}</ul>
    <p className="muted">Before any real integration: find the official developer documentation, confirm the needed features and commercial eligibility, confirm API access, then build only through the authorised interface.</p>
    <h2>Kitchens</h2><ul className="list grid">{d.kitchens.map((k: any) => <li key={k.id} className="card"><h3>{k.name}</h3><span className="muted">#{k.id} · {k.verification_status.toLowerCase()} · {k.methods.map((m: string) => METHOD_LABEL[m] ?? m).join(", ")}</span><span>Adapter: Manual</span></li>)}</ul></>);
}
export default function Page() { return <AdminPage adminOnly>{() => <View />}</AdminPage>; }
