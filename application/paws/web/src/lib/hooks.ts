"use client";
import { useCallback, useEffect, useState } from "react";
import { call } from "./client";
/** Loads a GET endpoint; `status` is the HTTP status so pages can tell "log in" from "not found". */
export function useGet<T = any>(path: string | null) {
  const [data, setData] = useState<T | null>(null); const [status, setStatus] = useState<number | null>(null); const [loading, setLoading] = useState(true);
  const reload = useCallback(async () => { if (!path) return; setLoading(true); const r = await call<T>(path); setStatus(r.status); setData(r.ok ? r.data : null); setLoading(false); }, [path]);
  useEffect(() => { reload(); }, [reload]);
  return { data, status, loading, reload, setData };
}

/** One hook for every paged list. The backend always answers { results, total, offset, limit, next_offset }; this reads exactly that. */
export function usePaged<T = any>(path: string | null, params: Record<string, string | undefined> = {}) {
  const qs = new URLSearchParams(Object.entries(params).filter(([, v]) => v !== undefined && v !== "") as [string, string][]).toString(); const key = path ? (qs ? `${path}?${qs}` : path) : null;
  const [rows, setRows] = useState<T[]>([]); const [total, setTotal] = useState(0); const [envelope, setEnvelope] = useState<Record<string, any> | null>(null); const [next, setNext] = useState<number | null>(null); const [loading, setLoading] = useState(true); const [error, setError] = useState<number | null>(null); const [tick, setTick] = useState(0);
  useEffect(() => {
    if (!key) { setLoading(false); return; } let live = true; setLoading(true); setRows([]); setNext(null);
    call<any>(key).then((r) => { if (!live) return; if (r.ok && r.data && Array.isArray(r.data.results)) { setRows(r.data.results); setTotal(r.data.total); setNext(r.data.next_offset); setEnvelope(r.data); setError(null); } else { setError(r.status || 500); setTotal(0); } setLoading(false); });
    return () => { live = false; };
  }, [key, tick]);
  const more = useCallback(async () => {
    if (next == null || !key) return; setLoading(true);
    const r = await call<any>(`${key}${qs ? "&" : "?"}offset=${next}`); if (r.ok && Array.isArray(r.data?.results)) { setRows((p) => [...p, ...r.data.results]); setNext(r.data.next_offset); } setLoading(false);
  }, [key, qs, next]);
  return { rows, total, loading, error, envelope, more, hasMore: next != null, reload: () => setTick((t) => t + 1), setRows };
}
