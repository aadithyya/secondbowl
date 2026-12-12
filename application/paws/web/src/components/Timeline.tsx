import { Check } from "./Icons";

type Step = { label: string; state: "done" | "current" | "todo"; sub?: string; time?: string };

export function Timeline({ steps }: { steps: Step[] }) {
  return (
    <ol className="timeline" aria-label="Order progress">
      {steps.map((s, i) => (
        <li key={s.label} className={`tl-item${s.state === "done" ? " done" : s.state === "current" ? " now" : ""}`} aria-current={s.state === "current" ? "step" : undefined}>
          <span className="tl-line" aria-hidden="true" />
          <span className="tdot" aria-hidden="true">{s.state === "done" ? <Check width={16} height={16} /> : i + 1}</span>
          <span className="tl-body">
            <span className="tl-label">{s.label}</span>
            <br />
            <span className="tl-sub">{s.sub ?? (s.state === "done" ? "Done" : s.state === "current" ? "In progress now" : "Coming up")}</span>
          </span>
          {s.time && <span className="tl-time">{s.time}</span>}
        </li>
      ))}
    </ol>
  );
}
