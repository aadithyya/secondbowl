"use client";
import { createContext, useContext, useEffect, useReducer, useState, type Dispatch, type ReactNode } from "react";
import { EMPTY, parseCart, reduce, type Action, type Cart } from "@/lib/cart";
const Ctx = createContext<{ cart: Cart; dispatch: Dispatch<Action>; ready: boolean }>({ cart: EMPTY, dispatch: () => {}, ready: false });
const KEY = "sb-cart-v1";
export const useCart = () => useContext(Ctx);
export function CartProvider({ children }: { children: ReactNode }) {
  const [cart, dispatch] = useReducer(reduce, EMPTY); const [ready, setReady] = useState(false);
  useEffect(() => { try { dispatch({ type: "load", cart: parseCart(localStorage.getItem(KEY)) }); } catch {} setReady(true); }, []);
  useEffect(() => { if (ready) try { localStorage.setItem(KEY, JSON.stringify(cart)); } catch {} }, [cart, ready]);
  return <Ctx.Provider value={{ cart, dispatch, ready }}>{children}</Ctx.Provider>;
}
