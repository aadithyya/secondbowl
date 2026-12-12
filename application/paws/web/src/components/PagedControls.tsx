"use client";
import Link from "next/link";
/** Loading, empty, error and "load more" states for any list built with usePaged. */
export function PagedControls({ shown, total, loading, hasMore, more, error, empty = "Nothing here." }: { shown: number; total: number; loading: boolean; hasMore: boolean; more: () => void; error?: number | null; empty?: string }) {
  if (error === 401 || error === 403) return <p className="note" role="alert">You don’t have access to this list. <Link href="/login">Log in</Link> with an account that does.</p>;
  return (<div style={{ textAlign: "center", margin: "12px 0" }} aria-live="polite">
    {error ? <p className="err" role="alert">This list could not be loaded. Please try again.</p> : loading ? <p className="muted">Loading…</p> : <p className="muted">{total === 0 ? empty : `Showing ${shown} of ${total}`}</p>}
    {hasMore && !loading && <button className="btn ghost small" onClick={more}>Load more</button>}</div>);
}
