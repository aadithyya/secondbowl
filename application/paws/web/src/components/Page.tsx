import Link from "next/link";
import type { ReactNode } from "react";
import { TopBar } from "./TopBar";
export function Page({ children, bare = false, top = true }: { children: ReactNode; bare?: boolean; top?: boolean }) {
  return <main id="main" className={`shell${bare ? " bare" : ""}`}>{top && <TopBar />}{children}
    {!bare && <footer className="foot muted">SecondBowl · A fuller bowl. A kinder world. · <Link href="/privacy">Privacy</Link></footer>}</main>;
}
