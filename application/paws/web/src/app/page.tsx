import Link from "next/link";
import { AnimalCharacter } from "@/components/AnimalCharacter";
import { FirstRun } from "@/components/FirstRun";
import { Greeting } from "@/components/Greeting";
import { Arrow, Compass, Pin } from "@/components/Icons";
import { Page } from "@/components/Page";
import { Recent } from "@/components/Recent";
import { ShelterCard } from "@/components/ShelterCard";
import { serverGet, type Shelter } from "@/lib/api";

export const dynamic = "force-dynamic";

export default async function Home() {
  const shelters = await serverGet<Shelter[]>("/shelters/");
  const needs = [...new Set((shelters ?? []).map((s) => s.current_need).filter(Boolean))].slice(0, 6);
  return (
    <Page>
      <FirstRun />
      <span className="chip" style={{ cursor: "default", marginBottom: 12 }}>
        <Pin width={14} height={14} style={{ marginRight: 6, color: "var(--accent)" }} />Kerala · pilot area
      </span>
      <Greeting />

      <form action="/explore" role="search" className="search-bar" style={{ marginBottom: 16 }}>
        <label className="muted" style={{ position: "absolute", left: -999 }} htmlFor="hq">Search shelters</label>
        <Compass width={20} height={20} />
        <input id="hq" name="q" type="search" placeholder="Search shelters, places or needs" />
        <button className="search-btn" aria-label="Search" type="submit"><Arrow width={16} height={16} /></button>
      </form>

      <section className="hero-card" aria-labelledby="hero-heading" style={{ marginBottom: 24 }}>
        <div style={{ background: "var(--surface-alt)", display: "grid", placeItems: "center", height: 176 }}>
          <AnimalCharacter character="white-dog" pose="front" width={120} alt="" priority />
        </div>
        <div className="hero-body">
          <h1 id="hero-heading" className="f-h1" style={{ margin: 0 }}>Every bowl deserves to be full.</h1>
          <p className="muted" style={{ margin: 0 }}>Help shelters provide food, comfort and care.</p>
          <Link className="btn" href="/explore">Find a shelter<Arrow width={18} height={18} /></Link>
        </div>
      </section>

      <div className="row" style={{ marginBottom: 12 }}>
        <h2 className="f-h3" style={{ margin: 0 }}>Nearby shelters</h2>
        <Link href="/explore" className="section-link">See all</Link>
      </div>
      {shelters === null ? (
        <p className="err" role="alert">We could not load shelters right now. Please try again in a moment.</p>
      ) : shelters.length ? (
        <ul className="list">{shelters.slice(0, 3).map((s, i) => <ShelterCard key={s.slug} s={s} i={i} />)}</ul>
      ) : (
        <div className="empty">
          <AnimalCharacter character="white-dog" pose="front" width={140} alt="A white dog waiting" />
          <h2 className="f-h3" style={{ margin: 0 }}>No shelters are open yet</h2>
          <p className="muted">Verified shelters will appear here as the pilot starts.</p>
        </div>
      )}

      <section className="how-box" aria-labelledby="how-heading" style={{ marginTop: 24 }}>
        <h2 id="how-heading" className="f-h3" style={{ margin: 0 }}>How SecondBowl works</h2>
        <ol className="steps">
          <li className="step">
            <span className="step-num">1</span>
            <div>
              <h3 className="f-title-md" style={{ margin: 0 }}>Find a shelter</h3>
              <p className="muted f-sm" style={{ margin: 0 }}>Browse verified animal shelters across Kerala and review their current food needs.</p>
            </div>
          </li>
          <li className="step">
            <span className="step-num">2</span>
            <div>
              <h3 className="f-title-md" style={{ margin: 0 }}>Provide food</h3>
              <p className="muted f-sm" style={{ margin: 0 }}>Choose eligible meals or kibble from partner kitchens for direct delivery.</p>
            </div>
          </li>
          <li className="step">
            <span className="step-num">3</span>
            <div>
              <h3 className="f-title-md" style={{ margin: 0 }}>See the impact</h3>
              <p className="muted f-sm" style={{ margin: 0 }}>Track kitchen preparation, shelter receipt confirmation, and feeding updates.</p>
            </div>
          </li>
        </ol>
      </section>

      {needs.length > 0 && (
        <>
          <h2 className="f-h3" style={{ margin: "24px 0 12px" }}>What shelters need now</h2>
          <div className="chips">
            {needs.map((n) => <Link key={n} className="chip" href={`/explore?q=${encodeURIComponent(n)}`}>{n}</Link>)}
          </div>
        </>
      )}

      <Recent />

      {shelters && shelters.length > 3 && (
        <p style={{ marginTop: 16 }}><Link className="btn ghost" href="/explore">Explore more shelters</Link></p>
      )}
      <p className="muted f-sm" style={{ marginTop: 20 }}>
        Food is reviewed by people before it can be ordered. A delivery mark is not the same as the shelter confirming it received the food.
      </p>
    </Page>
  );
}
