"use client";
import { useRouter } from "next/navigation";
import { useState } from "react";
import type { Food } from "@/lib/api";
import { conflicts } from "@/lib/cart";
import { inr } from "@/lib/format";
import { useCart } from "./CartProvider";
import { toItem } from "./FoodCard";
export function FoodActions({ food, shelter, shelterName }: { food: Food; shelter: string; shelterName: string }) {
  const { cart, dispatch } = useCart(); const router = useRouter(); const [n, setN] = useState(1); const [ask, setAsk] = useState(false);
  const put = (replace: boolean) => { dispatch({ type: replace ? "replace" : "add", shelter, shelterName, item: toItem(food) }); for (let i = 1; i < n; i++) dispatch({ type: "inc", id: food.id }); router.push(`/shelters/${shelter}`); };
  return (<div className="stack" style={{ marginTop: 8 }}>
    <div className="row"><strong>Quantity</strong><span className="qty"><button aria-label="Fewer" onClick={() => setN(Math.max(1, n - 1))}>−</button><span aria-live="polite">{n}</span><button aria-label="More" disabled={n >= food.available_qty} onClick={() => setN(n + 1)}>+</button></span></div>
    {ask ? <div className="note" role="alert">Your cart has food for another shelter or kitchen. One order goes to one shelter from one kitchen.
      <div className="row" style={{ marginTop: 8 }}><button className="btn small" onClick={() => put(true)}>Start a new cart</button><button className="btn small ghost" onClick={() => setAsk(false)}>Keep my cart</button></div></div>
      : <button className="btn" onClick={() => (conflicts(cart, shelter, food.provider) ? setAsk(true) : put(false))}>Add to cart · {inr(food.price_paise * n)}</button>}
  </div>);
}
