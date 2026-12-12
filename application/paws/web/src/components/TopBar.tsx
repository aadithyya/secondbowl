"use client";
import Link from "next/link";
import { Logo, User } from "./Icons";
import { NotificationBell } from "./NotificationBell";
import { useSession } from "./SessionProvider";

export function TopBar() {
  const { me } = useSession();
  return (
    <header className="topbar">
      <Link href="/" aria-label="SecondBowl home" style={{ textDecoration: "none" }}>
        <Logo />
      </Link>
      <span style={{ display: "flex", gap: 8, alignItems: "center" }}>
        <NotificationBell />
        <Link className="icon-btn" href={me ? "/profile" : "/login"} aria-label={me ? `Profile (${me.username})` : "Log in"}>
          {me ? <span style={{ fontWeight: 700, fontSize: 14 }}>{me.username[0].toUpperCase()}</span> : <User width={20} height={20} />}
        </Link>
      </span>
    </header>
  );
}
