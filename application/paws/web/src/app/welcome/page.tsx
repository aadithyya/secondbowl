import Link from "next/link";
import { AnimalCharacter } from "@/components/AnimalCharacter";
import { Arrow } from "@/components/Icons";

export default function Welcome() {
  return (
    <main id="main" className="splash">
      <div className="splash-top">
        <div className="boot-brand">
          <span className="boot-brand-text"><span className="white">Second</span><span className="white">Bowl</span></span>
        </div>
        <p style={{ fontSize: "1.15rem", fontWeight: 700, margin: 0 }}>A fuller bowl. A kinder world.</p>
      </div>
      <div>
        <div style={{ display: "flex", justifyContent: "center", alignItems: "flex-end", gap: 8, marginTop: -72 }} aria-hidden="false">
          <AnimalCharacter character="orange-dog" pose="front" width={96} priority />
          <AnimalCharacter character="yellow-dog" pose="front" width={70} priority />
          <AnimalCharacter character="blue-dog" pose="front" width={86} priority />
        </div>
        <div className="splash-sheet">
          <h1 className="f-h2" style={{ margin: 0 }}>No one should go hungry. Dogs too.</h1>
          <p className="muted f-body" style={{ margin: 0 }}>Feed a rescue shelter and see when they confirm it arrived.</p>
          <Link className="btn" href="/onboarding">Get started <Arrow width={20} height={20} /></Link>
          <Link href="/login" style={{ fontWeight: 700, color: "var(--accent)", fontSize: "var(--fs-label-lg)" }}>I already have an account</Link>
        </div>
      </div>
    </main>
  );
}
