"use client";
import Link from "next/link";
import { useState } from "react";
import type { Food } from "@/lib/api";
import { conflicts, type CartItem } from "@/lib/cart";
import { inr } from "@/lib/format";
import { useCart } from "./CartProvider";
import { Bowl, Check } from "./Icons";

export const toItem = (f: Food): Omit<CartItem, "qty"> => ({
  id: f.id, name: f.name, price_paise: f.price_paise, available: f.available_qty,
  provider: f.provider, quantity_label: f.quantity_label, methods: f.fulfillment_methods,
});

/** Food photo from the kitchen when it has one; otherwise a neutral bowl icon, never a stand-in photo. */
export function FoodCard({ f, shelter, shelterName }: { f: Food; shelter: string; shelterName: string }) {
  const { cart, dispatch } = useCart();
  const [ask, setAsk] = useState(false);
  const inCart = cart.items.find((i) => i.id === f.id)?.qty ?? 0;
  const add = () => (conflicts(cart, shelter, f.provider) ? setAsk(true) : dispatch({ type: "add", shelter, shelterName, item: toItem(f) }));

  return (
    <li className="card">
      <div className="fcard">
        <Link href={`/shelters/${shelter}/food/${f.id}`} className="ftile" aria-label={`${f.name}: view details`}>
          {f.photo_url ? <img src={f.photo_url} width={88} height={88} alt="" loading="lazy" decoding="async" style={{ width: "100%", height: "100%", objectFit: "cover" }} /> : <Bowl />}
        </Link>
        <div className="stack" style={{ gap: 4 }}>
          <h3 className="f-title-md"><Link href={`/shelters/${shelter}/food/${f.id}`} style={{ textDecoration: "none" }}>{f.name}</Link></h3>
          <span className="muted f-sm">{f.provider} · {f.quantity_label} · {f.available_qty} left</span>
          <span className="badge ok"><Check width={13} height={13} /> Approved for dogs</span>
          <span className="price">{inr(f.price_paise)}</span>
        </div>
        <button className="addbtn" onClick={add} aria-label={`Add ${f.name} to cart${inCart ? `, ${inCart} in cart` : ""}`} disabled={!f.available_qty}>+</button>
      </div>
      {ask && (
        <div className="note" role="alert" style={{ marginTop: 8 }}>
          Your cart has food for another shelter or kitchen. One order goes to one shelter from one kitchen.
          <div className="row" style={{ marginTop: 8 }}>
            <button className="btn small" onClick={() => { dispatch({ type: "replace", shelter, shelterName, item: toItem(f) }); setAsk(false); }}>Start a new cart</button>
            <button className="btn small ghost" onClick={() => setAsk(false)}>Keep my cart</button>
          </div>
        </div>
      )}
    </li>
  );
}
