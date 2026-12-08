# Design tokens

A small token layer is what keeps a redesign consistent after you leave: future edits
reach for `var(--space-4)` instead of inventing `18px`. Keep the set small - a token
nobody uses is noise.

## Default token set

Paste into the global stylesheet and then adjust colors to the project's palette.

```css
:root {
  /* Spacing: 4px grid. Most UI needs only 1-8. */
  --space-1: 0.25rem;  /* 4  */
  --space-2: 0.5rem;   /* 8  */
  --space-3: 0.75rem;  /* 12 */
  --space-4: 1rem;     /* 16 */
  --space-5: 1.25rem;  /* 20 */
  --space-6: 1.5rem;   /* 24 */
  --space-8: 2rem;     /* 32 */
  --space-10: 2.5rem;  /* 40 */
  --space-12: 3rem;    /* 48 */

  /* Radii */
  --radius-sm: 6px;    /* inputs, small buttons, badges */
  --radius-md: 8px;    /* buttons, nav items */
  --radius-lg: 12px;   /* cards, modals */
  --radius-full: 9999px;

  /* Neutrals (slate) */
  --color-bg: #f8fafc;          /* app background */
  --color-surface: #ffffff;     /* cards, sidebar */
  --color-surface-muted: #f1f5f9; /* hover, table header, subtle fills */
  --color-border: #e2e8f0;
  --color-border-strong: #cbd5e1;
  --color-text: #0f172a;        /* headings, primary text */
  --color-text-secondary: #475569;
  --color-text-muted: #64748b;  /* labels, captions */

  /* Accent */
  --color-primary: #2563eb;
  --color-primary-hover: #1d4ed8;
  --color-primary-subtle: #eff6ff; /* active nav bg, selected rows */

  /* Status */
  --color-success: #16a34a;  --color-success-subtle: #f0fdf4;
  --color-info: #2563eb;     --color-info-subtle: #eff6ff;
  --color-warning: #ca8a04;  --color-warning-subtle: #fefce8;
  --color-danger: #dc2626;   --color-danger-subtle: #fef2f2;

  /* Elevation: SaaS UIs are mostly flat; borders do the work, shadows are subtle. */
  --shadow-sm: 0 1px 2px rgba(15, 23, 42, 0.05);
  --shadow-md: 0 4px 12px rgba(15, 23, 42, 0.08);
  --shadow-lg: 0 12px 32px rgba(15, 23, 42, 0.12); /* dropdowns, modals */

  /* Typography */
  --font-sans: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
  --text-xs: 0.75rem;   /* 12 badges, table meta */
  --text-sm: 0.875rem;  /* 14 body in dense UIs, nav, table cells */
  --text-base: 1rem;    /* 16 */
  --text-lg: 1.125rem;  /* 18 card titles */
  --text-xl: 1.5rem;    /* 24 page titles */
  --text-2xl: 1.875rem; /* 30 KPI numbers */

  /* Layout */
  --sidebar-width: 248px;
  --sidebar-width-collapsed: 64px;
  --content-max-width: 1440px;
  --transition-fast: 150ms ease;

  /* Stacking: sidebar < sticky bars < dropdowns < modals */
  --z-sidebar: 40;
  --z-sticky: 30;
  --z-dropdown: 50;
  --z-modal: 100;
}
```

## Mapping an existing palette

- If the project documents colors (e.g. "Slate #0f172a, #64748b, #e2e8f0" in
  CLAUDE.md), set the matching tokens to exactly those values. The redesign should
  look like the same brand, refined - not a different product.
- If the app already uses a clear accent (buttons, active tab), keep it as
  `--color-primary` rather than swapping to the default blue.
- Status colors: if the app already shows green/blue/yellow/red badges, keep their
  hues and route them through the status tokens.
- If the project uses Tailwind, don't create parallel CSS variables for things
  Tailwind's theme already provides; extend `tailwind.config` instead, and apply the
  same scale via utility classes.

## Collapsing existing values onto the scale

Use the spacing audit output. Typical collapses:

| Found | Use |
|---|---|
| 2-5px | `--space-1` |
| 6-10px, 0.375-0.625rem | `--space-2` |
| 12-14px, 0.75-0.875rem | `--space-3` |
| 15-18px, 1-1.125rem | `--space-4` |
| 20-22px, 1.25rem | `--space-5` |
| 24-28px, 1.5-1.75rem | `--space-6` |
| 30-36px, 2-2.25rem | `--space-8` |

Radii: anything 4-7px -> `--radius-sm`, 8-10px -> `--radius-md`, 11-16px -> `--radius-lg`.

Leave chart internals (SVG coordinates, bar widths) alone - those are data geometry,
not spacing.

## Typography rules

- One font stack (`--font-sans`) on `body`; don't set font-family elsewhere.
- Use `font-variant-numeric: tabular-nums` on KPI numbers, table numeric columns and
  currency so digits line up.
- Weights: 400 body, 500 labels/nav, 600 headings and card titles. 700 only for KPI
  numbers if at all.
- Headings get `letter-spacing: -0.01em` to `-0.02em`; small uppercase labels get
  `letter-spacing: 0.04em`.
