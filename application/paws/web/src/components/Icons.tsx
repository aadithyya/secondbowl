import type { ReactNode, SVGProps } from "react";
const base = (p: SVGProps<SVGSVGElement>, d: ReactNode) => <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true" {...p}>{d}</svg>;
export const Home = (p: SVGProps<SVGSVGElement>) => base(p, <><path d="M3 11l9-8 9 8" /><path d="M5 10v10h14V10" /></>);
export const Compass = (p: SVGProps<SVGSVGElement>) => base(p, <><circle cx="11" cy="11" r="7" /><path d="M20 20l-4-4" /></>);
export const Receipt = (p: SVGProps<SVGSVGElement>) => base(p, <><path d="M6 3h12v18l-3-2-3 2-3-2-3 2z" /><path d="M9 8h6M9 12h6" /></>);
export const Chart = (p: SVGProps<SVGSVGElement>) => base(p, <><path d="M4 20V10M10 20V4M16 20v-7M22 20H2" /></>);
export const User = (p: SVGProps<SVGSVGElement>) => base(p, <><circle cx="12" cy="8" r="4" /><path d="M4 21c0-4 4-6 8-6s8 2 8 6" /></>);
export const Heart = (p: SVGProps<SVGSVGElement> & { filled?: boolean }) => { const { filled, ...r } = p; return <svg viewBox="0 0 24 24" fill={filled ? "currentColor" : "none"} stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true" {...r}><path d="M12 20s-7-4.5-7-10a4 4 0 0 1 7-2.5A4 4 0 0 1 19 10c0 5.5-7 10-7 10z" /></svg>; };
export const Back = (p: SVGProps<SVGSVGElement>) => base(p, <path d="M15 5l-7 7 7 7" />);
export const Arrow = (p: SVGProps<SVGSVGElement>) => base(p, <path d="M5 12h14M13 6l6 6-6 6" />);
export const Check = (p: SVGProps<SVGSVGElement>) => base(p, <path d="M5 12l5 5 9-10" />);
export const Pin = (p: SVGProps<SVGSVGElement>) => base(p, <><path d="M12 21s7-6 7-11a7 7 0 0 0-14 0c0 5 7 11 7 11z" /><circle cx="12" cy="10" r="2.5" /></>);
export const Bowl = (p: SVGProps<SVGSVGElement>) => base(p, <><path d="M3 12h18a9 9 0 0 1-18 0z" /><path d="M9 7c0-1.5 1-1.5 1-3M14 7c0-1.5 1-1.5 1-3" /></>);
export const Bell = (p: SVGProps<SVGSVGElement>) => base(p, <><path d="M6 17V11a6 6 0 0 1 12 0v6l2 2H4z" /><path d="M10 21a2 2 0 0 0 4 0" /></>);
export const Search = Compass;
export const Close = (p: SVGProps<SVGSVGElement>) => base(p, <path d="M6 6l12 12M18 6L6 18" />);
export const Shield = (p: SVGProps<SVGSVGElement>) => base(p, <><path d="M12 3l7 3v5c0 4.5-3 8-7 10-4-2-7-5.5-7-10V6z" /><path d="M9 12l2 2 4-4" /></>);
export const Clock = (p: SVGProps<SVGSVGElement>) => base(p, <><circle cx="12" cy="12" r="9" /><path d="M12 7v5l3 2" /></>);
export const Truck = (p: SVGProps<SVGSVGElement>) => base(p, <><path d="M1 4h13v11H1zM14 8h4l3 3v4h-7" /><circle cx="5" cy="18" r="2" /><circle cx="17" cy="18" r="2" /></>);
export const Paw = (p: SVGProps<SVGSVGElement>) => base(p, <><circle cx="7" cy="8" r="2" /><circle cx="12" cy="6" r="2" /><circle cx="17" cy="8" r="2" /><path d="M12 11c-3 0-5 2-5 4.5S9 20 12 20s5-2 5-4.5S15 11 12 11z" /></>);

/** SecondBowl wordmark: Second in Dark Cocoa, Bowl in Vibrant Orange (Montserrat). */
export function Logo({ size }: { size?: number }) {
  return (
    <span className="sb-logo">
      <span className="sb-logo-icon" aria-hidden="true">
        <svg viewBox="0 0 32 32" width={size ?? 36} height={size ?? 36}>
          <circle cx="16" cy="16" r="16" fill="#F94D00" />
          <path d="M7 15.5h18a9 9 0 0 1-18 0z" fill="#FFFFFF" />
          <path d="M16 14.6l-2.7-2.3c-1.5-1.6.5-3.6 2.7-1.7 2.2-1.9 4.2.1 2.7 1.7z" fill="#FFFFFF" />
        </svg>
      </span>
      <span className="sb-logo-text"><span className="sb-second">Second</span><span className="sb-bowl">Bowl</span></span>
    </span>
  );
}
