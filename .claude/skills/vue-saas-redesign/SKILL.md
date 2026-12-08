---
name: vue-saas-redesign
description: Redesign a Vue 3 application's UI into a modern SaaS-style interface - replaces a horizontal top nav bar with a collapsible vertical sidebar on the left, introduces a design-token layer (spacing scale, radii, shadows, colors), and runs a consistency pass so every page shares the same spacing, cards, headers and controls. Use this skill whenever the user wants to modernize, restyle, "make professional", "make it look like Linear/Vercel/Stripe", move navigation to a side/left panel, add a sidebar, fix inconsistent spacing, or give a Vue/Vite app a polished dashboard or admin-panel look - even if they don't say "SaaS" or "redesign" explicitly.
---

# Vue 3 SaaS Redesign

Turn a Vue 3 app with a top navigation bar into a modern SaaS layout: a left sidebar
(collapsible to an icon rail), a content area with a consistent page rhythm, and a
small set of design tokens that every component draws from.

The goal is a *visual* redesign. The app must do exactly what it did before: same
routes, same labels (including i18n calls), same events, same data. A redesign that
breaks a dropdown or drops a translated label is a regression, not a polish.

## Workflow

### 1. Audit before touching anything

Read enough to answer these questions; the answers drive every later step.

- **Project rules**: read `CLAUDE.md` / `README` / contributing docs. They often fix a
  palette, ban emojis, or require that `.vue` edits go through a specific subagent.
  Follow them - project rules beat this skill's defaults.
- **Shell**: where is the top nav? Usually `App.vue` or a `layouts/` component. Note
  every element in it: brand/logo, nav links, and utilities (language switcher,
  profile menu, notifications, search, theme toggle) and their props/events.
- **Routes**: read the router config. Nav items come from the *existing nav markup*
  (it has the real labels, order and i18n keys), cross-checked against routes. Don't
  invent pages or add routes that aren't linked today.
- **Global bars**: filter bars, breadcrumbs, banners rendered between nav and
  `<router-view>`. They need a new home in the content column.
- **Styling approach**: plain scoped CSS, global CSS in `App.vue`, Tailwind, a UI kit
  (Vuetify, PrimeVue, Element)? Work *with* what's there. Don't add Tailwind, an icon
  library or a component kit unless the project already uses it - new dependencies
  are a bigger decision than a restyle.
- **Spacing reality**: run the audit script to see how inconsistent spacing is:
  ```bash
  python <skill-dir>/scripts/spacing_audit.py <path-to-src>
  ```
  It lists every padding/margin/gap/radius value and flags ones off a 4px grid.
  Use it to decide which values collapse onto which tokens.

### 2. Introduce design tokens

Add CSS custom properties on `:root` in the global stylesheet (wherever global styles
already live - often the unscoped `<style>` in `App.vue`, or `src/assets/main.css`).
Read `references/design-tokens.md` for the token set and how to map an existing
palette onto it. If the project already declares a palette, the tokens *alias* those
colors rather than replacing them.

### 3. Build the layout shell

Replace the top-nav shell with a two-column grid: sidebar | content.

- Create an `AppSidebar.vue` component (put it next to existing components) and
  rewrite the shell in `App.vue` / the layout file. `references/sidebar.md` has a
  reference implementation and the behavior spec: collapse to an icon rail with state
  persisted in `localStorage`, auto-collapse on narrow viewports, accessible active
  state, tooltips when collapsed.
- Each nav item needs an icon for the collapsed rail. Use small inline SVGs (24x24
  viewBox, `stroke="currentColor"`, 1.5-2 stroke width) defined in the sidebar
  component. Pick a recognizable metaphor per page (grid for overview, box for
  inventory, cart/receipt for orders, chart for reports, etc.). No emojis.
- Move utilities (language switcher, profile menu, etc.) into the sidebar footer, and
  check each one's dropdown still opens fully on-screen: a menu that opened
  *downward* from a top bar now needs to open *upward* or to the right from the
  sidebar footer. Also check it in collapsed mode where the footer is ~64px wide.
- Move global bars (filters etc.) to the top of the content column, sticky if they
  were sticky before.
- Keep modals and overlays at the app root so they still cover the sidebar; make
  sure their z-index is above the sidebar's.

### 4. Consistency pass across pages

This is what makes it look professional rather than "same app, nav moved". Go page by
page and apply the rules in `references/polish-checklist.md`: one page header
pattern, one card style, one table style, one button scale, spacing only from tokens.

Prefer replacing literal values with `var(--token)` in existing selectors over
rewriting markup. Change templates only when a page has no consistent structure to
style (e.g. a page with no header wrapper). Don't change script logic in views.

For large apps, do the shell + tokens first, then pages in order of traffic
(dashboard/home first). If you run out of budget, a consistent shell with tokens
applied to shared classes is a better stopping point than half-restyled pages.

### 5. Verify

- **Build**: run the project's build (`npm run build` or equivalent). It must pass.
- **Behavior**: grep that every route linked before is still linked, every
  `t('...')` key used in the old nav is still used, and every event handler on the
  moved utilities is still bound.
- **Visual**: if a browser tool is available (Playwright MCP, etc.) and a dev server
  can run, screenshot the main pages at ~1440px expanded, ~1440px collapsed, and
  ~900px, and check the console for errors. Look at the screenshots - overlapping
  text, clipped dropdowns and horizontal scrollbars are the usual failures.
  If no browser is available, say so in the summary rather than claiming a visual check.

### 6. Report

Finish with a short summary: files created/changed, the token set, nav items with
their icons, where each utility moved, what was verified and how, and anything left
undone (pages not restyled, known rough edges).

## Reference files

- `references/design-tokens.md` - token set, palette mapping, typography scale. Read in step 2.
- `references/sidebar.md` - sidebar behavior spec + reference component and shell. Read in step 3.
- `references/polish-checklist.md` - per-page consistency rules. Read in step 4.
- `scripts/spacing_audit.py` - spacing/radius inventory of `.vue`/`.css` files. Run in step 1, and again at the end to show the before/after.
