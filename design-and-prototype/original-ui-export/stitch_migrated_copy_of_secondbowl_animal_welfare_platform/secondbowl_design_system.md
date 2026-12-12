---
name: "SecondBowl — Animal Welfare Design System"
description: "Warm, editorial, and trustworthy mobile-first design system for SecondBowl, built on a 60% Pure White, 30% Warm Ivory, and 10% Vibrant Orange (#F94D00) palette with Manrope typography."
---

# SecondBowl Design System

## Overview
SecondBowl is an animal-shelter food-support platform connecting compassionate supporters in Kerala, India with verified animal shelters and fulfilling kitchens. The visual language is crisp, warm, editorial, and calm—communicating compassion, kindness, and positive action without feeling like a generic food-delivery app or SaaS dashboard.

## Colors
The interface follows a **60 / 30 / 10** color balance:
- **60% Pure White (`#FFFFFF`)**: Dominant page backgrounds, spacious content sections, empty spaces, and main surface areas.
- **30% Warm Ivory (`#FFF7ED`)**: Supporting section backgrounds, shelter cards, secondary card surfaces, supporting panels, and gentle visual separation.
- **10% Vibrant Orange (`#F94D00`)**: Primary CTA buttons ("Find a shelter", "Support this shelter", "Add to bowl", "Checkout"), selected navigation states, and key highlights.

```yaml
colors:
  primary: "#493329"
  on-primary: "#FFFFFF"
  primary-hover: "#38261E"
  secondary: "#FFF7ED"
  on-secondary: "#493329"
  accent: "#F94D00"
  on-accent: "#242424"
  accent-hover: "#DC4400"
  background: "#FFFFFF"
  on-background: "#493329"
  surface: "#FFF7ED"
  on-surface: "#493329"
  surface-container: "#F7EFE5"
  on-surface-variant: "#493329"
  surface-elevated: "#FFFFFF"
  text-primary: "#493329"
  text-secondary: "#78665B"
  text-muted: "#78665B"
  border: "#EAE0D5"
  border-subtle: "#EAE0D5"
  success: "#39845B"
  on-success: "#FFFFFF"
  warning: "#D99A27"
  on-warning: "#493329"
  error: "#B93832"
  on-error: "#FFFFFF"
```

## Typography
**Manrope** is the primary UI typeface across all roles, chosen for its warm geometric clarity, open counters, and high legibility on mobile screens. **Montserrat** (`brand`) is used for every **SecondBowl** brand wordmark. Numeric prices (`₹`), quantities, and order references use `tabular-nums`.

```yaml
typography:
  display-lg:
    fontFamily: "Manrope"
    fontSize: 36px
    fontWeight: 700
    lineHeight: 44px
    letterSpacing: -0.5px
  display-lg-mobile:
    fontFamily: "Manrope"
    fontSize: 28px
    fontWeight: 700
    lineHeight: 34px
    letterSpacing: -0.4px
  headline-lg:
    fontFamily: "Manrope"
    fontSize: 24px
    fontWeight: 700
    lineHeight: 30px
    letterSpacing: -0.3px
  headline-md:
    fontFamily: "Manrope"
    fontSize: 20px
    fontWeight: 700
    lineHeight: 26px
    letterSpacing: -0.2px
  title-lg:
    fontFamily: "Manrope"
    fontSize: 18px
    fontWeight: 600
    lineHeight: 24px
  title-md:
    fontFamily: "Manrope"
    fontSize: 16px
    fontWeight: 600
    lineHeight: 22px
  body-md:
    fontFamily: "Manrope"
    fontSize: 15px
    fontWeight: 400
    lineHeight: 22px
  body-sm:
    fontFamily: "Manrope"
    fontSize: 13px
    fontWeight: 400
    lineHeight: 19px
  label-lg:
    fontFamily: "Manrope"
    fontSize: 14px
    fontWeight: 600
    lineHeight: 20px
  label-sm:
    fontFamily: "Manrope"
    fontSize: 12px
    fontWeight: 600
    lineHeight: 16px
```

## Layout & Spacing
Mobile-first single-column layout built for `390px` viewports with comfortable one-handed touch targets (`min-h-[44px]`), generous Warm Ivory breathing room, and a clean 8px rhythm.

```yaml
spacing:
  xs: 4px
  sm: 8px
  md: 16px
  lg: 24px
  xl: 32px
  2xl: 48px
```

## Elevation & Depth
Surfaces rely on tonal separation (`#FFFFFF` Pure White canvas → `#FFF7ED` Warm Ivory cards → `#F7EFE5` supporting panels) paired with subtle 1px borders (`#EAE0D5`) and restrained, soft shadows. No glassmorphism, no heavy drop shadows, and no decorative gradients.

## Shapes
Consistent, approachable rounded corners without excessive pill overuse.

```yaml
rounded:
  sm: 6px
  DEFAULT: 10px
  md: 12px
  lg: 16px
  xl: 20px
  full: 9999px
```

## Motion & Micro-interaction
Calm, responsive feedback on taps and state transitions without bouncy or looping distractions.

```yaml
motion:
  state-change:
    duration: 150ms
    delay: 0ms
    timingFunction: ease-out
  surface-enter:
    duration: 240ms
    delay: 0ms
    timingFunction: cubic-bezier(0.2, 0, 0, 1)
```

## Voice & Content Strategy
- **Tone**: Warm, respectful, transparent, and hopeful. Focus on positive care and real outcomes rather than guilt or distress.
- **Clarity**: Grounded status labels that accurately reflect shelter receipt vs. kitchen delivery. Never mark an order as received merely because it was paid.
- **Do's and Don'ts**:
  - **Do**: Keep Pure White (`#FFFFFF`) as the dominant background, Warm Ivory (`#FFF7ED`) for supporting cards and panels, Dark Cocoa (`#493329`) for readable text and structure, and Vibrant Orange (`#F94D00`) strictly for primary actions and selected navigation states.
  - **Don't**: Use blue-purple gradients, glassmorphism, nested card clutter, fake veterinary badges, or bone symbols in the bowl logo.

## Components

Component implementations live as individual HTML sticker sheet files in
`components/`. Each file contains the canonical, styled HTML components with
`<!-- COMPONENT: name -->` comment markers. Read each file before use.

- **Badge** → `@components/badge.html` — `badge-numeric`, `badge-dot`
- **Button** → `@components/button.html` — `button-primary`, `button-icon`, `button-with-icon`
- **Card** → `@components/card.html` — `card-elevated`, `card-action`, `card-interactive`, `card-interactive-2`
- **Searchbar** → `@components/searchbar.html` — `searchbar-standard`, `searchbar-with-suggestions`
- **Typography** → `@components/typography.html` — `typography-display`, `typography-body`, `typography-label`
