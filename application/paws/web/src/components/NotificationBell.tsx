"use client";
import Link from "next/link";
import { useEffect, useState } from "react";
import { call } from "@/lib/client";
import { Bell } from "./Icons";
import { useSession } from "./SessionProvider";

export function NotificationBell() {
  const { me } = useSession();
  const [n, setN] = useState(0);
  useEffect(() => {
    if (me) call("/notifications/").then((r) => r.ok && setN(r.data?.unread ?? 0)); // paged response carries unread at the top level
  }, [me]);
  if (!me) return null;
  return (
    <Link className="icon-btn" href="/notifications" aria-label={n ? `Notifications, ${n} unread` : "Notifications"}>
      <Bell />
      {n > 0 && <span className="notif-dot" aria-hidden="true" />}
    </Link>
  );
}
