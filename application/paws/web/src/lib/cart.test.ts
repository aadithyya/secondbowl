import { describe, expect, it } from "vitest";
import { EMPTY, conflicts, count, parseCart, reduce, totals } from "./cart";
import { inr } from "./format";
const item = (id: number, provider = "Kitchen A", available = 3) => ({ id, name: "Rice", price_paise: 12000, available, provider, quantity_label: "1 kg", methods: ["DIRECT_DELIVERY"] });
const add = (c = EMPTY, i = item(1)) => reduce(c, { type: "add", shelter: "s1", shelterName: "S1", item: i });
describe("cart", () => {
  it("adds, then increments the same item up to stock", () => {
    let c = add(); c = add(c); c = add(c); c = add(c);
    expect(c.items[0].qty).toBe(3);
  });
  it("refuses a second provider until the user replaces the cart", () => {
    const c = add(); expect(conflicts(c, "s1", "Kitchen B")).toBe(true);
    expect(add(c, item(2, "Kitchen B"))).toBe(c);
    expect(reduce(c, { type: "replace", shelter: "s1", shelterName: "S1", item: item(2, "Kitchen B") }).provider).toBe("Kitchen B");
  });
  it("refuses a second shelter too", () => {
    expect(conflicts(add(), "s2", "Kitchen A")).toBe(true);
  });
  it("does not add sold-out food", () => { expect(add(EMPTY, item(1, "Kitchen A", 0))).toBe(EMPTY); });
  it("empties completely when the last item goes", () => {
    expect(reduce(add(), { type: "dec", id: 1 })).toBe(EMPTY); expect(reduce(add(), { type: "remove", id: 1 })).toBe(EMPTY);
  });
  it("totals match the server's rule (fee + floor tax)", () => {
    const c = add(add()); const cfg = { fulfillment_fees_paise: { DIRECT_DELIVERY: 4000 }, tax_rate_percent: 0, payment_mode: "test" };
    expect(totals(c, cfg, "DIRECT_DELIVERY")).toEqual({ sub: 24000, fee: 4000, tax: 0, total: 28000 }); expect(count(c)).toBe(2);
    expect(totals(c, { ...cfg, tax_rate_percent: 5 }, "DIRECT_DELIVERY").tax).toBe(1200);
  });
  it("survives corrupt saved carts", () => { expect(parseCart("{oops")).toBe(EMPTY); expect(parseCart(null)).toBe(EMPTY); });
  it("formats rupees", () => { expect(inr(28000)).toBe("₹280"); expect(inr(12050)).toBe("₹120.50"); });
});
