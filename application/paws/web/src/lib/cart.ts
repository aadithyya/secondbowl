export type CartItem = { id: number; name: string; price_paise: number; qty: number; available: number; provider: string; quantity_label: string; methods: string[] };
export type Cart = { shelter: string | null; shelterName: string; provider: string | null; items: CartItem[] };
export const EMPTY: Cart = { shelter: null, shelterName: "", provider: null, items: [] };
export type Action =
  | { type: "add" | "replace"; shelter: string; shelterName: string; item: Omit<CartItem, "qty"> }
  | { type: "inc" | "dec" | "remove"; id: number } | { type: "clear" } | { type: "load"; cart: Cart };
export const conflicts = (c: Cart, shelter: string, provider: string) => c.items.length > 0 && (c.shelter !== shelter || c.provider !== provider);
export function reduce(c: Cart, a: Action): Cart {
  switch (a.type) {
    case "load": return a.cart;
    case "clear": return EMPTY;
    case "replace": return reduce(EMPTY, { ...a, type: "add" });
    case "add": {
      if (conflicts(c, a.shelter, a.item.provider)) return c;               // caller must ask the user, then dispatch "replace"
      if (c.items.some((i) => i.id === a.item.id)) return reduce(c, { type: "inc", id: a.item.id });
      if (a.item.available < 1) return c;
      return { shelter: a.shelter, shelterName: a.shelterName, provider: a.item.provider, items: [...c.items, { ...a.item, qty: 1 }] };
    }
    case "inc": return { ...c, items: c.items.map((i) => (i.id === a.id ? { ...i, qty: Math.min(i.qty + 1, i.available) } : i)) };
    case "dec": { const items = c.items.map((i) => (i.id === a.id ? { ...i, qty: i.qty - 1 } : i)).filter((i) => i.qty > 0); return items.length ? { ...c, items } : EMPTY; }
    case "remove": { const items = c.items.filter((i) => i.id !== a.id); return items.length ? { ...c, items } : EMPTY; }
  }
}
export const count = (c: Cart) => c.items.reduce((n, i) => n + i.qty, 0);
export const subtotal = (c: Cart) => c.items.reduce((n, i) => n + i.qty * i.price_paise, 0);
export type Config = { fulfillment_fees_paise: Record<string, number>; tax_rate_percent: number; payment_mode: string };
export function totals(c: Cart, cfg: Config, method: string) {
  const sub = subtotal(c), fee = cfg.fulfillment_fees_paise[method] ?? 0, tax = Math.floor((sub * cfg.tax_rate_percent) / 100);
  return { sub, fee, tax, total: sub + fee + tax };
}
export const parseCart = (raw: string | null): Cart => { try { const c = raw && JSON.parse(raw); return c && Array.isArray(c.items) ? c : EMPTY; } catch { return EMPTY; } };
