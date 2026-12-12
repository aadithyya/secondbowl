import Link from "next/link";
import { AnimalCharacter } from "./AnimalCharacter";
import { Check, Pin } from "./Icons";
import { SaveButton } from "./SaveButton";
import type { Shelter } from "@/lib/api";

const CAST = ["orange-dog", "yellow-dog", "blue-dog", "white-dog", "black-dog"] as const;
export const TINT = ["#F2D4C2", "#DCEBF6", "#FCEBC6", "#DDEEE2", "#EDE6F7"];

/** Shelter photo when the shelter has uploaded one; otherwise a tinted panel with a small character accent. */
export function ShelterCard({ s, i }: { s: Shelter; i: number }) {
  return (
    <li className="card scard">
      <div className="cover" style={{ background: TINT[i % 5] }}>
        {s.cover_url ? (
          <img
            src={s.cover_url}
            srcSet={s.cover_srcset ?? undefined}
            width={s.cover_width ?? 560}
            height={s.cover_height ?? 264}
            sizes="(max-width: 700px) 100vw, 380px"
            alt={`Photo shared by ${s.name}`}
            loading={i < 2 ? "eager" : "lazy"}
            decoding="async"
            style={{ width: "100%", height: "100%", objectFit: "cover" }}
          />
        ) : (
          <AnimalCharacter character={CAST[i % 5]} pose="front" width={74} alt="" />
        )}
        <span className="heart"><SaveButton slug={s.slug} name={s.name} /></span>
      </div>
      <div className="body">
        <div className="row">
          <h3 className="f-title-lg"><Link href={`/shelters/${s.slug}`} style={{ textDecoration: "none" }}>{s.name}</Link></h3>
          {s.demo && <span className="badge demo">Demo</span>}
        </div>
        <span className="muted f-sm"><Pin width={14} height={14} style={{ marginRight: 4 }} />{s.locality}, {s.district}{s.dog_count != null ? ` · ${s.dog_count} dogs` : ""}</span>
        <span className="badge dark"><Check width={13} height={13} /> Verified shelter</span>
        {s.current_need && <span className="need-pill">Needs: <strong>{s.current_need}</strong></span>}
        <Link href={`/shelters/${s.slug}`} className="btn primary-dk small" style={{ justifySelf: "start" }}>View shelter</Link>
      </div>
    </li>
  );
}
