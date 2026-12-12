"use client";
import Link from "next/link";
import { useEffect, useState } from "react";
import { AnimalCharacter } from "@/components/AnimalCharacter";
import { BackBar } from "@/components/BackBar";
import { Page } from "@/components/Page";
import { ShelterCard } from "@/components/ShelterCard";
import { useSession } from "@/components/SessionProvider";
import { call } from "@/lib/client";
import type { Shelter } from "@/lib/api";
export default function Saved() {
  const { me, version } = useSession(); const [rows, setRows] = useState<Shelter[] | null>(null);
  useEffect(() => { if (me) call<Shelter[]>("/me/saved-shelters/").then((r) => setRows(r.ok ? r.data : [])); }, [me, version]);
  return (<Page top={false}><BackBar title="Saved shelters" />
    {me === null ? <p>Please <Link href="/login?next=/saved">log in</Link> to see your saved shelters.</p> : rows === null ? <p>Loading…</p>
      : !rows.length ? <div className="empty"><AnimalCharacter character="white-dog" pose="front" width={140} alt="A white dog" /><h2>No saved shelters yet</h2><p className="muted">Tap the heart on a shelter to find it here later.</p><Link className="btn inline" href="/explore">Explore shelters</Link></div>
      : <ul className="list grid">{rows.map((s, i) => <ShelterCard key={s.slug} s={s} i={i} />)}</ul>}</Page>);
}
