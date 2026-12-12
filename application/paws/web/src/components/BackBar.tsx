"use client";
import { useRouter } from "next/navigation";
import type { ReactNode } from "react";
import { Back } from "./Icons";

export function BackBar({ title, right }: { title?: string; right?: ReactNode }) {
  const router = useRouter();
  return (
    <header className="topbar">
      <button className="icon-btn" aria-label="Go back" onClick={() => (history.length > 1 ? router.back() : router.push("/"))}>
        <Back />
      </button>
      {title && <strong className="f-title-md">{title}</strong>}
      <span style={{ minWidth: 40, display: "inline-grid", justifyItems: "end" }}>{right}</span>
    </header>
  );
}
