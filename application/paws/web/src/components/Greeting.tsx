"use client";
import { useSession } from "./SessionProvider";

export function Greeting() {
  const { me } = useSession();
  return (
    <h1 className="f-h1" style={{ margin: "8px 0 4px" }}>
      Hello{me ? `, ${me.username}` : ""}. Who shall we feed today?
    </h1>
  );
}
