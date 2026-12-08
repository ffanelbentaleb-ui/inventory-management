# Polish checklist (per page)

The professional look comes from repetition: the same few patterns used everywhere.
Pick one pattern for each item below, apply it everywhere, and resist page-specific
variations.

## Page rhythm
- Content padding `--space-8` (32px) on desktop, `--space-4` under 768px.
- Vertical gap between page sections `--space-6` (24px). Gap inside grids of cards
  `--space-4` to `--space-6` - pick one and use it on every page.
- One max content width (`--content-max-width`), centered.

## Page header
- Every page starts with the same header: title (`--text-xl`, 600, `--color-text`) +
  optional one-line description (`--text-sm`, `--color-text-muted`), and optional
  actions right-aligned on the same row.
- Space below header: `--space-6`.
- If the app already has a shared class (e.g. `.page-header`), restyle that class
  globally instead of each page.

## Cards
- Default (bordered, flat): `background: var(--color-surface)`,
  `border: 1px solid var(--color-border)`, `border-radius: var(--radius-lg)`,
  `box-shadow: var(--shadow-sm)` or none, padding `--space-6`.
- Card header row: title `--text-sm`/`--text-base` 600 on the left, actions/meta on the
  right, `--space-4` below. Same on every card.
- No nested cards with their own borders; inside a card use dividers or muted fills.
- Hover elevation only on cards that are clickable.

## KPI / stat cards
- Label on top (`--text-xs`/`--text-sm`, muted, 500), value below (`--text-2xl`, 600,
  tabular-nums), optional delta/status as a small badge below or beside.
- Equal heights in a row (`align-items: stretch` in the grid).
- Status colors only on the badge or a thin accent, not the whole card background.

## Tables
- Inside a card, flush to the card edges (card padding 0 for the table, or negative margins).
- Header: `--color-surface-muted` background or just muted uppercase `--text-xs` labels
  with `letter-spacing: 0.04em`; 1px bottom border.
- Rows: `--text-sm`, padding `--space-3` `--space-4`, 1px `--color-border` dividers,
  hover `--color-surface-muted`. Numbers right-aligned and tabular-nums.
- Wrap in `overflow-x: auto` so wide tables scroll inside the card, not the page.

## Badges / status pills
- `--radius-full`, `--text-xs`, 500, padding `2px var(--space-2)`, subtle background +
  strong text of the same status hue (`--color-success-subtle` / `--color-success`).

## Buttons & inputs
- Heights: 36px default, 32px small. Radius `--radius-md` for buttons, `--radius-sm`
  or `--radius-md` for inputs - consistent everywhere.
- Primary: `--color-primary` bg, white text. Secondary: surface bg + border.
  Ghost: no border, muted text, hover fill.
- Inputs/selects: 1px `--color-border`, focus ring `0 0 0 3px` of
  `--color-primary-subtle` plus `--color-primary` border.
- Every interactive element has a visible `:focus-visible` style.

## Modals & dropdowns
- `--radius-lg`, `--shadow-lg`, 1px border, padding `--space-6`; overlay
  `rgba(15, 23, 42, 0.4)`. z-index from the tokens.

## Empty / loading states
- Same muted text style and spacing on every page; don't leave raw "Loading..." text
  in different places and sizes.

## What to leave alone
- Chart geometry (SVG coordinates, bar widths, axis math). You may restyle chart
  colors to tokens and its surrounding card.
- Script logic, API calls, computed properties, event names.
- Copy/text content and i18n keys.
