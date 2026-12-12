"use client";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { AnimalCharacter } from "@/components/AnimalCharacter";
import { BackBar } from "@/components/BackBar";
import { useCart } from "@/components/CartProvider";
import { Page } from "@/components/Page";
import { useSession } from "@/components/SessionProvider";
import { totals, type Config } from "@/lib/cart";
import { call } from "@/lib/client";
import { inr, METHOD_LABEL } from "@/lib/format";
const MSG: Record<string, string> = { insufficient_stock: "Some food sold out while you were choosing. Please lower the quantity.", not_approved: "One item can’t be ordered right now (it may be waiting for review, or food ordering is closed). Please remove it.",
  shelter_unavailable: "This shelter can’t take orders right now.", provider_unavailable: "This kitchen can’t take orders right now.", bad_method: "That delivery choice isn’t offered. Pick another." };
export default function CartPage() {
  const { cart, dispatch, ready } = useCart(); const { me } = useSession(); const router = useRouter();
  const [cfg, setCfg] = useState<Config | null>(null); const [method, setMethod] = useState(""); const [err, setErr] = useState(""); const [busy, setBusy] = useState(false);
  useEffect(() => { call<any>("/config/").then((r) => r.ok && setCfg(r.data)); }, []);
  // The backend can close food ordering entirely (no food-safety sign-off in force). Say so before the supporter checks out.
  const closed = cfg && (cfg as any).food_ordering_open === false;
  const methods = cart.items[0]?.methods ?? [];
  useEffect(() => { if (methods.length && !methods.includes(method)) setMethod(methods[0]); }, [methods.join(), method]);
  if (!ready) return null;
  if (!cart.items.length) return (<Page top={false}><BackBar title="Cart" /><div className="empty"><AnimalCharacter character="yellow-dog" pose="front" width={150} alt="A yellow dog next to an empty cart" /><h1>Your cart is empty</h1><p className="muted">Pick a shelter to see food it can use.</p><Link className="btn inline" href="/explore">Find a shelter</Link></div></Page>);
  const t = cfg && method ? totals(cart, cfg, method) : null;
  async function place() {
    setBusy(true); setErr("");
    const sig = JSON.stringify([cart.items.map((i) => [i.id, i.qty]), method]); let key = "";
    try { const saved = JSON.parse(sessionStorage.getItem("sb-order-key") ?? "null"); key = saved?.sig === sig ? saved.key : ""; } catch {}
    if (!key) { key = crypto.randomUUID(); try { sessionStorage.setItem("sb-order-key", JSON.stringify({ sig, key })); } catch {} }   // same cart + retry = same order
    const r = await call<any>("/orders/", "POST", { shelter: cart.shelter, fulfillment_method: method, items: cart.items.map((i) => ({ listing_id: i.id, quantity: i.qty })) }, { "Idempotency-Key": key });
    setBusy(false);
    if (r.ok) { try { sessionStorage.removeItem("sb-order-key"); } catch {} dispatch({ type: "clear" }); router.push(`/pay/${r.data.reference}`); }
    else setErr(MSG[r.data?.code] ?? r.data?.message ?? "Something went wrong. Please try again.");
  }
  return (<Page top={false}><BackBar title="Your cart" />
    <p>For <strong>{cart.shelterName}</strong> · from {cart.provider}</p>
    <ul className="list">{cart.items.map((i) => (
      <li key={i.id} className="card"><div className="row"><h3>{i.name}</h3><span className="price">{inr(i.price_paise * i.qty)}</span></div>
        <div className="muted">{inr(i.price_paise)} each · {i.quantity_label}</div>
        <div className="row"><span className="qty"><button aria-label={`Fewer ${i.name}`} onClick={() => dispatch({ type: "dec", id: i.id })}>−</button><span aria-live="polite">{i.qty}</span>
          <button aria-label={`More ${i.name}`} disabled={i.qty >= i.available} onClick={() => dispatch({ type: "inc", id: i.id })}>+</button></span>
          <button className="chip" onClick={() => dispatch({ type: "remove", id: i.id })}>Remove</button></div></li>))}</ul>
    <fieldset style={{ border: 0, padding: 0, margin: 0 }} className="stack"><legend><h2 style={{ margin: "0 0 8px" }}>How should it get there?</h2></legend>
      {methods.map((m) => <label key={m} className="radio-card"><input type="radio" name="m" checked={method === m} onChange={() => setMethod(m)} />
          <span>{(METHOD_LABEL[m] ?? m)}{cfg && <span className="muted"> · {cfg.fulfillment_fees_paise[m] ? inr(cfg.fulfillment_fees_paise[m]) : "no charge"}</span>}</span></label>)}</fieldset>
    {t && <div className="card totals" style={{ marginTop: 14 }}><div className="totals-row"><span>Food</span><span>{inr(t.sub)}</span></div><div className="totals-row"><span>Delivery</span><span>{t.fee ? inr(t.fee) : "Free"}</span></div>{t.tax > 0 && <div className="totals-row"><span>Tax</span><span>{inr(t.tax)}</span></div>}<div className="totals-row grand"><span>Total</span><span>{inr(t.total)}</span></div></div>}
    {err && <p className="err" role="alert" style={{ marginTop: 12 }}>{err}</p>}
    {closed && <div className="note" role="status" style={{ marginTop: 12 }}>Food ordering is paused while our food-safety criteria are reviewed. You can still fill your cart; checkout will open again once a qualified reviewer signs off the criteria.</div>}
    <div style={{ marginTop: 16 }}>{me === null ? <Link className="btn" href="/login?next=/cart">Log in to check out</Link>
      : <button className="btn" disabled={busy || !t || me === undefined || !!closed} onClick={place}>{busy ? "Placing order…" : `Check out${t ? ` · ${inr(t.total)}` : ""}`}</button>}</div>
  </Page>);
}
