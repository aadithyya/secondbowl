"use client";
import Link from "next/link";
import { useEffect, useState } from "react";
import { call } from "@/lib/client";
import { Heart } from "./Icons";
import { useSession } from "./SessionProvider";

export function Recent() {
  const { me, version } = useSession();
  const [rows, setRows] = useState<{ slug: string; name: string }[]>([]);
  const [savedList, setSavedList] = useState<{ slug: string; name: string }[]>([]);

  useEffect(() => {
    if (!me) return;
    call<any[]>("/orders/").then((r) => {
      if (!r.ok) return;
      const seen = new Map<string, string>();
      r.data.forEach((o) => seen.set(o.shelter_slug, o.shelter));
      setRows([...seen].slice(0, 3).map(([slug, name]) => ({ slug, name })));
    });
  }, [me]);

  useEffect(() => {
    if (me) call<any[]>("/me/saved-shelters/").then((r) => r.ok && setSavedList(r.data.slice(0, 3).map((s) => ({ slug: s.slug, name: s.name }))));
  }, [me, version]);

  if (!me || (!rows.length && !savedList.length)) return null;
  return (
    <>
      {rows.length > 0 && (
        <>
          <h2 className="f-h3" style={{ margin: "24px 0 12px" }}>Recently supported</h2>
          <div className="chips">{rows.map((s) => <Link key={s.slug} className="chip" href={`/shelters/${s.slug}`}>{s.name}</Link>)}</div>
        </>
      )}
      {savedList.length > 0 && (
        <>
          <h2 className="f-h3" style={{ margin: "24px 0 12px" }}>Saved shelters</h2>
          <div className="chips">
            {savedList.map((s) => (
              <Link key={s.slug} className="chip" href={`/shelters/${s.slug}`}>
                <Heart filled width={14} height={14} style={{ marginRight: 6, color: "var(--accent)" }} />{s.name}
              </Link>
            ))}
            <Link className="chip" href="/saved">See all</Link>
          </div>
        </>
      )}
    </>
  );
}
