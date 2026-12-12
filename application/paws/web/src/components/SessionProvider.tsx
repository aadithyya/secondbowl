"use client";
import { createContext, useCallback, useContext, useEffect, useRef, useState, type ReactNode } from "react";
import { call } from "@/lib/client";
export type Me = { id: number; username: string; roles: string[]; shelters: string[]; providers: number[] } | null;
type Ctx = { me: Me | undefined; saved: Set<string>; version: number; toggleSaved: (slug: string) => Promise<"login" | boolean>; refresh: () => Promise<Me> };
const C = createContext<Ctx>({ me: undefined, saved: new Set(), version: 0, toggleSaved: async () => "login", refresh: async () => null });
export const useSession = () => useContext(C);
export function SessionProvider({ children }: { children: ReactNode }) {
  const [me, setMe] = useState<Me | undefined>(undefined); const [saved, setSaved] = useState<Set<string>>(new Set()); const [version, setVersion] = useState(0);   // version bumps after the server has answered, so lists refetch safely
  const first = useRef<Promise<Me> | null>(null); const savedRef = useRef<Set<string>>(new Set());
  const refresh = useCallback(async (): Promise<Me> => {
    const r = await call("/auth/me/");
    if (!r.ok) { savedRef.current = new Set(); setSaved(new Set()); setMe(null); return null; }
    const x = await call<{ slug: string }[]>("/me/saved-shelters/"); const n = new Set<string>(x.ok ? x.data.map((v) => v.slug) : []);
    savedRef.current = n; setSaved(n); setMe(r.data);          // both arrive together, so a late list can never overwrite a tap
    return r.data;
  }, []);
  useEffect(() => { first.current = refresh(); }, [refresh]);
  const toggleSaved = useCallback(async (slug: string): Promise<"login" | boolean> => {
    const who = await (first.current ?? Promise.resolve(me ?? null));   // a tap during the first load waits for it
    if (!who) return "login"; const on = !savedRef.current.has(slug);
    const next = new Set(savedRef.current); on ? next.add(slug) : next.delete(slug); savedRef.current = next; setSaved(new Set(next));   // instant feedback
    const r = await call(`/me/saved-shelters/${slug}/`, on ? "PUT" : "DELETE");
    if (!r.ok) { const back = new Set(savedRef.current); on ? back.delete(slug) : back.add(slug); savedRef.current = back; setSaved(new Set(back)); }
    setVersion((v) => v + 1);
    return on;
  }, [me]);
  return <C.Provider value={{ me, saved, version, toggleSaved, refresh }}>{children}</C.Provider>;
}
