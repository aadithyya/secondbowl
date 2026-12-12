"use client";
import Link from "next/link";
import { usePathname } from "next/navigation";
import type { ReactNode } from "react";
import { Logo } from "./Icons";
import { NotificationBell } from "./NotificationBell";
import { useSession, type Me } from "./SessionProvider";

const TABS = {
  shelter: [["/shelter", "Orders"], ["/shelter/history", "History"], ["/shelter/requirements", "Needs"], ["/", "App"]],
  provider: [["/provider", "Orders"], ["/provider/listings", "Listings"], ["/provider/profile", "Kitchen"], ["/", "App"]],
} as const;

/** Role portals share the SecondBowl look but use a task-first layout: their own navigation, no cart, no shopping content. */
export function PortalPage({ kind, children }: { kind: "shelter" | "provider"; children: (me: NonNullable<Me>) => ReactNode }) {
  const { me } = useSession();
  const path = usePathname();
  const ok = me && (kind === "shelter" ? me.shelters.length : me.providers.length) > 0;
  const word = kind === "shelter" ? "shelter" : "kitchen";
  const active = (h: string) => h !== "/" && (h === `/${kind}` ? path === h || path.startsWith(`/${kind}/orders`) : path.startsWith(h));
  return (
    <main id="main" className="shell">
      <header className="topbar">
        <Link href="/" aria-label="SecondBowl home" style={{ textDecoration: "none" }}><Logo /></Link>
        <span style={{ display: "flex", gap: 8, alignItems: "center" }}>
          <span className="badge neutral">{kind === "shelter" ? "Shelter portal" : "Kitchen portal"}</span>
          <NotificationBell />
        </span>
      </header>
      {me === undefined ? (
        <p className="muted">Loading…</p>
      ) : me === null ? (
        <p>Please <Link href={`/login?next=${path}`} style={{ color: "var(--accent)", fontWeight: 700 }}>log in</Link> to use the {word} portal.</p>
      ) : !ok ? (
        <div className="card">
          <h3 className="f-title-lg" style={{ margin: 0 }}>This account isn't linked to a {word}</h3>
          <p className="muted">Register your {word} to get started. A SecondBowl admin reviews every application.</p>
          <Link className="btn" href={`/${kind}/apply`}>Register your {word}</Link>
        </div>
      ) : children(me)}
      <nav className="bottomnav" aria-label={`${kind} portal`}>
        <div className="bottomnav-inner" style={{ gridTemplateColumns: `repeat(${TABS[kind].length}, 1fr)` }}>
          {TABS[kind].map(([h, l]) => (
            <Link key={h} href={h} aria-current={active(h) ? "page" : undefined}>
              <span className="nav-indicator" aria-hidden="true" />
              <span>{l}</span>
            </Link>
          ))}
        </div>
      </nav>
    </main>
  );
}
