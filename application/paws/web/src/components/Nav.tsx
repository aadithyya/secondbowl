"use client";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { Chart, Compass, Home, Receipt, User } from "./Icons";

const TABS = [
  ["/", "Home", Home],
  ["/explore", "Discover", Compass],
  ["/orders", "Orders", Receipt],
  ["/impact", "Impact", Chart],
  ["/profile", "Profile", User],
] as const;

const HIDE = ["/welcome", "/onboarding", "/login", "/register", "/forgot-password", "/reset-password"];

export const inPortal = (p: string) =>
  p === "/shelter" || p.startsWith("/shelter/") ||
  p === "/provider" || p.startsWith("/provider/") ||
  p === "/admin" || p.startsWith("/admin/");

export function BottomNav() {
  const path = usePathname();
  if (HIDE.includes(path) || inPortal(path)) return null;
  const active = (h: string) => (h === "/" ? path === "/" : path.startsWith(h));
  return (
    <nav className="bottomnav" aria-label="Primary navigation">
      <div className="bottomnav-inner">
        {TABS.map(([h, label, Icon]) => (
          <Link key={h} href={h} aria-current={active(h) ? "page" : undefined}>
            <span className="nav-indicator" aria-hidden="true" />
            <Icon />
            <span>{label}</span>
          </Link>
        ))}
      </div>
    </nav>
  );
}
