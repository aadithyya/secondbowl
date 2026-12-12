"use client";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { AnimalCharacter } from "@/components/AnimalCharacter";
const SLIDES = [
  { c: "yellow-dog", p: "front", t: "Find verified shelters", b: "Every shelter is checked by our team before it appears." },
  { c: "white-dog", p: "front", t: "Choose food approved for dogs", b: "People review each food. Only approved food can be ordered." },
  { c: "blue-dog", p: "look-up", t: "Track it to the shelter", b: "See delivery, the shelter’s own confirmation, and their update." },
] as const;
export default function Onboarding() {
  const router = useRouter(); const [i, setI] = useState(0); const s = SLIDES[i];
  const finish = () => { try { localStorage.setItem("sb-onboarded", "1"); } catch {} router.push("/"); };
  return (<main id="main" className="shell bare" style={{ minHeight: "100svh", display: "grid", alignContent: "space-between" }}>
    <div className="row"><span className="muted">{i + 1} of {SLIDES.length}</span><button className="chip" onClick={finish}>Skip</button></div>
    <div style={{ textAlign: "center" }}><div className="obpic"><AnimalCharacter character={s.c} pose={s.p} width={170} alt="" priority /></div><h1>{s.t}</h1><p className="muted" style={{ fontSize: "var(--fs-body)" }}>{s.b}</p></div>
    <div className="stack"><div className="dots" aria-hidden="true">{SLIDES.map((_, k) => <i key={k} className={k === i ? "on" : ""} />)}</div>
      <button className="btn" onClick={() => (i < SLIDES.length - 1 ? setI(i + 1) : finish())}>{i < SLIDES.length - 1 ? "Continue" : "Get started"}</button></div></main>);
}
