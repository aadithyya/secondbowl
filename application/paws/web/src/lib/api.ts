const API_BASE = process.env.API_URL ?? "http://127.0.0.1:8000";
/** Server-side read of public data. Returns null on any failure so pages can show a calm message. */
export async function serverGet<T>(path: string): Promise<T | null> {
  try { const r = await fetch(`${API_BASE}/api/v1${path}`, { cache: "no-store" }); return r.ok ? ((await r.json()) as T) : null; } catch { return null; }
}
export type Shelter = { name: string; slug: string; locality: string; district: string; description: string; cover_url: string | null; cover_srcset: string | null; cover_width: number | null; cover_height: number | null; demo?: boolean; dog_count: number | null; current_need: string; receiving_hours: string };
export type Food = { id: number; name: string; provider: string; price_paise: number; quantity_label: string; available_qty: number; category: string; photo_url: string | null; photo_srcset: string | null; photo_width: number | null; photo_height: number | null; demo?: boolean; preparation: string; seasoning: string; shelf_life_hours: number | null; cross_contamination: string; ingredients: string; storage_info: string; suitability: string; fulfillment_methods: string[] };
