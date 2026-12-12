"use client";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { count, subtotal } from "@/lib/cart";
import { inr } from "@/lib/format";
import { useCart } from "./CartProvider";
export function CartBar() {
  const { cart } = useCart(); const path = usePathname(); const n = count(cart);
  if (!n || path.startsWith("/shelter/") || path.startsWith("/provider") || path.startsWith("/admin") || ["/cart", "/welcome", "/onboarding", "/login", "/register"].includes(path) || path.startsWith("/pay/")) return null;
  return <Link href="/cart" className="cartpill" aria-label={`Open cart, ${n} items`}><span>{n} {n === 1 ? "item" : "items"} · {inr(subtotal(cart))}</span><span>View cart</span></Link>;
}
