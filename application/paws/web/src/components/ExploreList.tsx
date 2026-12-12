"use client";
import { useEffect, useMemo, useState } from "react";
import type { Shelter } from "@/lib/api";
import { AnimalCharacter } from "./AnimalCharacter";
import { Compass } from "./Icons";
import { ShelterCard } from "./ShelterCard";

export function ExploreList({ shelters, initialQ = "" }: { shelters: Shelter[]; initialQ?: string }) {
  const [q, setQ] = useState(initialQ);
  const [term, setTerm] = useState(initialQ.toLowerCase());
  const [district, setDistrict] = useState("");

  useEffect(() => {
    const t = setTimeout(() => setTerm(q.trim().toLowerCase()), 200);
    return () => clearTimeout(t);
  }, [q]);

  const districts = useMemo(() => [...new Set(shelters.map((s) => s.district))].sort(), [shelters]);
  const shown = shelters.filter(
    (s) =>
      (!district || s.district === district) &&
      (!term || `${s.name} ${s.locality} ${s.district} ${s.current_need}`.toLowerCase().includes(term)),
  );

  return (
    <>
      <form role="search" onSubmit={(e) => e.preventDefault()} className="search-bar">
        <label className="muted" style={{ position: "absolute", left: -999 }} htmlFor="explore-q">Search shelters, places or what they need</label>
        <Compass width={20} height={20} />
        <input id="explore-q" type="search" placeholder="Search shelter name, district, or town..." value={q} onChange={(e) => setQ(e.target.value)} />
      </form>

      {districts.length > 1 && (
        <div className="chips" role="group" aria-label="Filter by district" style={{ marginTop: 12 }}>
          <button className={`chip district-btn${!district ? " active" : ""}`} aria-pressed={!district} onClick={() => setDistrict("")}>All districts</button>
          {districts.map((d) => (
            <button key={d} className={`chip district-btn${district === d ? " active" : ""}`} aria-pressed={district === d} onClick={() => setDistrict(district === d ? "" : d)}>{d}</button>
          ))}
        </div>
      )}

      <p className="muted f-sm" aria-live="polite" style={{ margin: "12px 0" }}>{shown.length} {shown.length === 1 ? "shelter" : "shelters"}</p>

      {shown.length ? (
        <ul className="list">{shown.map((s, i) => <ShelterCard key={s.slug} s={s} i={i} />)}</ul>
      ) : (
        <div className="empty">
          <AnimalCharacter character="blue-dog" pose="look-up" width={150} alt="A curious blue dog" />
          <h2 className="f-h3" style={{ margin: 0 }}>No matching shelters found</h2>
          <p className="muted f-sm">Try clearing your search or choosing another Kerala district.</p>
          <button className="btn small inline" onClick={() => { setQ(""); setDistrict(""); }}>Show all shelters</button>
        </div>
      )}
    </>
  );
}
