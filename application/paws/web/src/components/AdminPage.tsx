"use client";
import Link from "next/link";
import { usePathname } from "next/navigation";
import type { ReactNode } from "react";
import { Logo } from "./Icons";
import { NotificationBell } from "./NotificationBell";
import { useSession, type Me } from "./SessionProvider";

const BOTH = ["admin", "operations"], ADMIN = ["admin"];
const ITEMS: [string, string, string[]][] = [
  ["/admin", "Overview", BOTH], ["/admin/orders", "Orders", BOTH], ["/admin/disputes", "Disputes", BOTH],
  ["/admin/food", "Food review", BOTH], ["/admin/media", "Photos", BOTH],
  ["/admin/shelters", "Shelters", ADMIN], ["/admin/providers", "Kitchens", ADMIN], ["/admin/change-requests", "Profile changes", ADMIN],
  ["/admin/payments", "Payments", ADMIN], ["/admin/users", "Users", ADMIN],
  ["/admin/integrations", "Integrations", ADMIN], ["/admin/operations", "Operations", ADMIN], ["/admin/config", "Settings", ADMIN], ["/admin/audit", "Audit log", ADMIN],
];

/** Admin and operations staff. Operations see the queues and manage manual orders; only admins decide. The server enforces the same split. */
export function AdminPage({ adminOnly = false, children }: { adminOnly?: boolean; children: (ctx: { me: NonNullable<Me>; isAdmin: boolean }) => ReactNode }) {
  const { me } = useSession();
  const path = usePathname();
  const roles = me?.roles ?? [];
  const isAdmin = roles.includes("admin");
  const staff = isAdmin || roles.includes("operations");
  return (
    <main id="main" className="shell wide">
      <header className="topbar" style={{ position: "static" }}>
        <Link href="/" aria-label="SecondBowl home" style={{ textDecoration: "none" }}><Logo /></Link>
        <span style={{ display: "flex", gap: 8, alignItems: "center" }}>
          <span className="badge neutral">{isAdmin ? "Admin" : "Operations"}</span>
          <NotificationBell />
        </span>
      </header>
      {me === undefined ? (
        <p className="muted">Loading…</p>
      ) : me === null ? (
        <p>Please <Link href={`/login?next=${path}`} style={{ color: "var(--accent)", fontWeight: 700 }}>log in</Link> to use the admin area.</p>
      ) : !staff ? (
        <div className="card">
          <h3 className="f-title-lg" style={{ margin: 0 }}>This area is for SecondBowl staff</h3>
          <Link className="btn" href="/">Back to the app</Link>
        </div>
      ) : (
        <>
          <nav className="adminnav" aria-label="Admin">
            {ITEMS.filter(([, , r]) => r.some((x) => roles.includes(x))).map(([h, l]) => (
              <Link key={h} href={h} aria-current={(h === "/admin" ? path === h : path.startsWith(h)) ? "page" : undefined}>{l}</Link>
            ))}
          </nav>
          {adminOnly && !isAdmin ? <p className="note">This page is for administrators only.</p> : children({ me, isAdmin })}
        </>
      )}
    </main>
  );
}
