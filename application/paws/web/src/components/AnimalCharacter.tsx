import manifest from "../../public/illustrations/manifest.json";

type Entry = (typeof manifest)[number];
export type CharacterId = Entry["character"];

const label = (s: string) => s.replace(/-/g, " ");

/** Looks up a verified extracted asset. Never invents a missing view: returns null and warns. */
export function findCharacter(character: string, pose: string): Entry | undefined {
  const matches = manifest.filter((e) => e.character === character && e.pose === pose);
  return matches.find((e) => e.id === `${character}--${pose}`) ?? matches[0];
}

type Props = {
  character: CharacterId;
  pose?: string;
  /** rendered width in px; height follows the asset's real aspect ratio (no layout shift) */
  width?: number;
  /** optional round backdrop colour, e.g. "var(--sky)" */
  background?: string;
  /** pass "" for purely decorative use */
  alt?: string;
  priority?: boolean;
};

export function AnimalCharacter({ character, pose = "front", width = 160, background, alt, priority = false }: Props) {
  const entry = findCharacter(character, pose);
  if (!entry) {
    console.warn(`AnimalCharacter: no verified asset for ${character}/${pose}`);
    return null;
  }
  const [w, h] = entry.size;
  const img = (
    <img
      src={`/illustrations/${entry.file}`}
      width={width}
      height={Math.round((width * h) / w)}
      alt={alt ?? `${label(entry.character)}, ${label(entry.pose)} view`}
      loading={priority ? "eager" : "lazy"}
      decoding="async"
    />
  );
  if (!background) return img;
  return (
    <span style={{ display: "inline-grid", placeItems: "end center", padding: 12, borderRadius: "50%", background }}>
      {img}
    </span>
  );
}
