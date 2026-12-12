"use client";
import { usePathname, useRouter } from "next/navigation";
import { Heart } from "./Icons";
import { useSession } from "./SessionProvider";

export function SaveButton({ slug, name }: { slug: string; name: string }) {
  const { saved, toggleSaved } = useSession();
  const router = useRouter();
  const path = usePathname();
  const on = saved.has(slug);
  return (
    <button
      className="icon-btn"
      aria-pressed={on}
      aria-label={on ? `Remove ${name} from saved shelters` : `Save ${name}`}
      style={on ? { color: "var(--accent)", borderColor: "var(--accent)" } : undefined}
      onClick={async (e) => {
        e.preventDefault();
        if ((await toggleSaved(slug)) === "login") router.push(`/login?next=${encodeURIComponent(path)}`);
      }}
    >
      <Heart filled={on} />
    </button>
  );
}
