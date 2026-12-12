# SecondBowl design system (as implemented in the Next.js app)

Authoritative source: `application/paws/web/src/styles/sb.css` plus the shared components in
`application/paws/web/src/components/`. Derived from the original Stitch UI export in
`design-and-prototype/` and applied across all four role experiences.

## Palette (60/30/10)

| Role | Token | Value | Use |
|---|---|---|---|
| 60% | `--background` | `#FFFFFF` Pure White | page canvas |
| 30% | `--surface` | `#FFF7ED` Warm Ivory | cards, panels |
| 10% | `--accent` | `#F94D00` Vibrant Orange | primary CTAs, selected nav, active indicators only |
| Structure | `--primary` | `#493329` Dark Cocoa | text, outlines |
| Secondary text | `--muted` | `#78665B` | captions, helper text |
| Border | `--border` | `#EAE0D5` | hairlines, inputs |
| Support | `--success` / `--warning` / `--error` | `#39845B` / `#D99A27` / `#B93832` | badges and alerts (with tinted backgrounds) |

No glassmorphism, no blue/purple gradients, no bone symbols in the bowl logo.

## Type

- UI: **Manrope** (variable, self-hosted via `@fontsource-variable/manrope`).
- Wordmark: **Montserrat** 700/800 (`@fontsource/montserrat`).
- Google Fonts `@import` rules were removed: fonts load from the bundled packages, so the app
  renders correctly offline and in environments that block third-party requests.
- Scale: display 36, h1 28, h2 24, h3 20, title-lg 18, title-md 16, body 15, sm 13, label-lg 14, label-sm 12.
- Rupee amounts use tabular numerals (`font-feature-settings: 'tnum'`, `.tabnum`, `.price`).
- Helper classes: `.f-display .f-h1 .f-h2 .f-h3 .f-title-lg .f-title-md .f-body .f-sm .f-label-lg .f-label-sm .brand .muted .price`.

## Spacing, radii, motion

- 8px rhythm: `--s-xs 4`, `--s-sm 8`, `--s-md 16`, `--s-lg 24`, `--s-xl 32`, `--s-2xl 48`.
- Radii: 6 (`--r-sm`), 10 (`--r`), 12 (`--r-md`), 16 (`--r-lg`), 20 (`--r-xl`), pill.
- Motion: `--t-state` 150ms ease-out for state changes, `--t-enter` 240ms cubic-bezier for surface enter.
  `prefers-reduced-motion` disables all animation and transition.
- Mobile-first at 390px; `--shell-max: 560px`; desktop breakpoint at 900px (bottom nav becomes top nav,
  lists become two columns, `--shell-max-wide: 1040px` for admin).

## Shared building blocks

- `components/Page.tsx`: `main.shell` + `TopBar` + footer; `bare`/`top` props for focused flows.
- `components/TopBar.tsx`: wordmark logo, notification bell, profile/login icon button.
- `components/Nav.tsx`: bottom navigation (Home, Discover, Orders, Impact, Profile); hidden in portals.
- `components/PortalPage.tsx`: shelter/kitchen portal shell with its own tabs.
- `components/AdminPage.tsx`: admin/operations shell with role-filtered navigation.
- `components/CartBar.tsx`, `CartProvider.tsx`: floating cart pill.
- `components/ShelterCard.tsx`, `FoodCard.tsx`, `Timeline.tsx`, `Icons.tsx`, `AnimalCharacter.tsx`:
  reusable cards, progress timeline, inline SVG icon set, and illustrated animal characters
  (webp assets in `public/illustrations/` with a verified manifest; the component never invents a
  missing view).

## Accessibility in the system

- Visible skip link (`.skip`) to `#main`.
- `:focus-visible` outline 3px on every interactive element; inputs keep a visible focus ring.
- Minimum 44-48px touch targets on buttons, nav and form controls.
- Reduced-motion support; `aria-current="page"` on active navigation; `aria-pressed` on filter chips;
  live regions (`role="status"`, `aria-live="polite"`) for asynchronous messages; `role="alert"` for errors.
- Illustrations accept `alt=""` when decorative and descriptive alt text otherwise.

## Where it is applied

All four role experiences: supporter (`/`, `/explore`, `/shelters/[slug]`, cart, pay, orders, impact,
profile), shelter portal (`/shelter/*`), kitchen portal (`/provider/*`) and admin/operations
(`/admin/*`). The standalone HTML prototype under `design-and-prototype/` remains a design reference only.
