"use client";
import { useRouter } from "next/navigation";
import { useEffect } from "react";
/** Sends first-time visitors to the welcome screen once; returning visitors never see it again. */
export function FirstRun() {
  const router = useRouter();
  useEffect(() => { try { if (!localStorage.getItem("sb-onboarded")) router.replace("/welcome"); } catch {} }, [router]);
  return null;
}
