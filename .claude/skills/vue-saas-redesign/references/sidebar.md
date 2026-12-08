# Sidebar: behavior spec and reference implementation

## Behavior spec

| Aspect | Expected |
|---|---|
| Width | `--sidebar-width` (~248px) expanded, `--sidebar-width-collapsed` (64px) collapsed |
| Position | Sticky/fixed full height (`height: 100vh`), own scroll if nav overflows; content column scrolls independently of nothing - the page scrolls normally |
| Sections | Brand (top) -> nav list (grows) -> footer (utilities + collapse toggle) |
| Active item | `--color-primary-subtle` background, `--color-primary` text/icon, `aria-current="page"`. Root `/` must match exactly, other items match their path prefix (so `/orders/42` highlights Orders) |
| Hover | `--color-surface-muted` background, text darkens |
| Focus | Visible `:focus-visible` ring (2px `--color-primary`, offset 2px). Never remove outlines without replacing them |
| Collapsed | Icons only, centered; labels hidden visually but kept for screen readers via `aria-label`; native `title` tooltip with the label; brand shows a monogram/mark only |
| Toggle | A button in the footer (or next to the brand) with `aria-expanded` and `aria-label` ("Collapse sidebar"/"Expand sidebar"). State persisted in `localStorage` |
| Narrow viewport | Below ~1024px, default to collapsed (unless the user explicitly expanded it). Don't build an off-canvas drawer unless asked |
| Motion | Animate `width` / grid column with `--transition-fast`; respect `prefers-reduced-motion` |
| Icons | Inline SVG, 20px rendered, `stroke="currentColor"`, `aria-hidden="true"`. No emojis, no new icon dependency |

## Reference component

Adapt names, labels and i18n to the project. If the project uses Options API
throughout, match it; otherwise `<script setup>` is fine. Labels must come from the
same source as the old nav (e.g. `t('nav.inventory')`), not hard-coded strings.

```vue
<template>
  <aside class="sidebar" :class="{ collapsed }" aria-label="Main navigation">
    <div class="sidebar-brand">
      <span class="brand-mark" aria-hidden="true">{{ brandInitial }}</span>
      <div v-if="!collapsed" class="brand-text">
        <span class="brand-name">{{ brandName }}</span>
        <span v-if="brandSubtitle" class="brand-subtitle">{{ brandSubtitle }}</span>
      </div>
    </div>

    <nav class="sidebar-nav">
      <router-link
        v-for="item in items"
        :key="item.to"
        :to="item.to"
        class="nav-item"
        :class="{ active: isActive(item) }"
        :aria-current="isActive(item) ? 'page' : undefined"
        :aria-label="collapsed ? item.label : undefined"
        :title="collapsed ? item.label : undefined"
      >
        <svg class="nav-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor"
             stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
          <path v-for="(d, i) in icons[item.icon]" :key="i" :d="d" />
        </svg>
        <span v-if="!collapsed" class="nav-label">{{ item.label }}</span>
      </router-link>
    </nav>

    <div class="sidebar-footer">
      <slot name="footer" :collapsed="collapsed" />
      <button
        type="button"
        class="collapse-toggle"
        :aria-expanded="!collapsed"
        :aria-label="collapsed ? 'Expand sidebar' : 'Collapse sidebar'"
        :title="collapsed ? 'Expand sidebar' : 'Collapse sidebar'"
        @click="toggle"
      >
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75"
             stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
          <path :d="collapsed ? 'M9 6l6 6-6 6' : 'M15 6l-6 6 6 6'" />
        </svg>
      </button>
    </div>
  </aside>
</template>

<script setup>
import { computed, onMounted, onBeforeUnmount, ref, watch } from 'vue'
import { useRoute } from 'vue-router'

const props = defineProps({
  items: { type: Array, required: true },       // [{ to, label, icon }]
  brandName: { type: String, required: true },
  brandSubtitle: { type: String, default: '' },
})
const emit = defineEmits(['update:collapsed'])

const STORAGE_KEY = 'sidebar-collapsed'
const route = useRoute()
const brandInitial = computed(() => props.brandName.charAt(0).toUpperCase())

const stored = localStorage.getItem(STORAGE_KEY)
const narrow = window.matchMedia('(max-width: 1023px)')
const collapsed = ref(stored !== null ? stored === 'true' : narrow.matches)

const onViewportChange = (e) => { if (localStorage.getItem(STORAGE_KEY) === null) collapsed.value = e.matches }
onMounted(() => narrow.addEventListener('change', onViewportChange))
onBeforeUnmount(() => narrow.removeEventListener('change', onViewportChange))

const toggle = () => {
  collapsed.value = !collapsed.value
  localStorage.setItem(STORAGE_KEY, String(collapsed.value))
}
watch(collapsed, (v) => emit('update:collapsed', v), { immediate: true })

const isActive = (item) =>
  item.to === '/' ? route.path === '/' : route.path === item.to || route.path.startsWith(item.to + '/')

// Simple stroke icons (24x24). Add/replace paths to fit the app's pages.
const icons = {
  home: ['M3 10.5 12 3l9 7.5', 'M5 9.5V21h14V9.5'],
  grid: ['M4 4h7v7H4z', 'M13 4h7v7h-7z', 'M4 13h7v7H4z', 'M13 13h7v7h-7z'],
  box: ['M21 8 12 3 3 8v8l9 5 9-5z', 'M3 8l9 5 9-5', 'M12 13v8'],
  cart: ['M3 4h2l2.4 11h11.2L21 7H6.2', 'M9 20h.01', 'M18 20h.01'],
  receipt: ['M6 3h12v18l-3-2-3 2-3-2-3 2z', 'M9 8h6', 'M9 12h6'],
  wallet: ['M3 7h18v12H3z', 'M3 7l2-3h12l2 3', 'M16 13h2'],
  trend: ['M3 17l6-6 4 4 8-8', 'M15 7h6v6'],
  chart: ['M4 20V10', 'M10 20V4', 'M16 20v-7', 'M22 20H2'],
  file: ['M14 3H6v18h12V7z', 'M14 3v4h4', 'M9 13h6', 'M9 17h6'],
  users: ['M16 19v-1a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v1', 'M9 10a3 3 0 1 0 0-6 3 3 0 0 0 0 6', 'M22 19v-1a4 4 0 0 0-3-3.9', 'M16 4.1a3 3 0 0 1 0 5.8'],
  settings: ['M12 15a3 3 0 1 0 0-6 3 3 0 0 0 0 6', 'M19.4 15a1.7 1.7 0 0 0 .3 1.8l.1.1a2 2 0 1 1-2.8 2.8l-.1-.1a1.7 1.7 0 0 0-2.9 1.2V21a2 2 0 1 1-4 0v-.1a1.7 1.7 0 0 0-2.9-1.2l-.1.1a2 2 0 1 1-2.8-2.8l.1-.1A1.7 1.7 0 0 0 3 15H3a2 2 0 1 1 0-4h.1a1.7 1.7 0 0 0 1.2-2.9l-.1-.1a2 2 0 1 1 2.8-2.8l.1.1A1.7 1.7 0 0 0 9 4.6V3a2 2 0 1 1 4 0v.1a1.7 1.7 0 0 0 2.9 1.2l.1-.1a2 2 0 1 1 2.8 2.8l-.1.1a1.7 1.7 0 0 0 1.2 2.9H21a2 2 0 1 1 0 4h-.1a1.7 1.7 0 0 0-1.5 1z'],
}
</script>

<style scoped>
.sidebar {
  position: sticky; top: 0; height: 100vh;
  width: var(--sidebar-width);
  display: flex; flex-direction: column;
  background: var(--color-surface);
  border-right: 1px solid var(--color-border);
  z-index: var(--z-sidebar);
  transition: width var(--transition-fast);
}
.sidebar.collapsed { width: var(--sidebar-width-collapsed); }

.sidebar-brand { display: flex; align-items: center; gap: var(--space-3); height: 64px; padding: 0 var(--space-4); border-bottom: 1px solid var(--color-border); }
.brand-mark { flex: none; width: 32px; height: 32px; display: grid; place-items: center; border-radius: var(--radius-md); background: var(--color-text); color: var(--color-surface); font-weight: 600; font-size: var(--text-sm); }
.brand-text { display: flex; flex-direction: column; min-width: 0; }
.brand-name { font-weight: 600; font-size: var(--text-sm); color: var(--color-text); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.brand-subtitle { font-size: var(--text-xs); color: var(--color-text-muted); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }

.sidebar-nav { flex: 1; overflow-y: auto; padding: var(--space-3); display: flex; flex-direction: column; gap: var(--space-1); }
.nav-item { display: flex; align-items: center; gap: var(--space-3); height: 36px; padding: 0 var(--space-3); border-radius: var(--radius-md); color: var(--color-text-secondary); font-size: var(--text-sm); font-weight: 500; text-decoration: none; white-space: nowrap; transition: background var(--transition-fast), color var(--transition-fast); }
.nav-item:hover { background: var(--color-surface-muted); color: var(--color-text); }
.nav-item.active { background: var(--color-primary-subtle); color: var(--color-primary); }
.nav-item:focus-visible, .collapse-toggle:focus-visible { outline: 2px solid var(--color-primary); outline-offset: 2px; }
.nav-icon { flex: none; width: 20px; height: 20px; }
.collapsed .nav-item { justify-content: center; padding: 0; }
.collapsed .sidebar-brand { justify-content: center; padding: 0; }

.sidebar-footer { border-top: 1px solid var(--color-border); padding: var(--space-3); display: flex; flex-direction: column; gap: var(--space-2); }
.collapse-toggle { align-self: flex-end; width: 32px; height: 32px; display: grid; place-items: center; border: 1px solid var(--color-border); border-radius: var(--radius-md); background: var(--color-surface); color: var(--color-text-muted); cursor: pointer; }
.collapse-toggle svg { width: 16px; height: 16px; }
.collapsed .collapse-toggle { align-self: center; }

@media (prefers-reduced-motion: reduce) { .sidebar, .nav-item { transition: none; } }
</style>
```

## Reference shell (App.vue)

```vue
<div class="app-shell">
  <AppSidebar :items="navItems" :brand-name="t('nav.companyName')" :brand-subtitle="t('nav.subtitle')">
    <template #footer="{ collapsed }">
      <!-- existing utilities, with ALL their original props/events -->
      <LanguageSwitcher :compact="collapsed" />
      <ProfileMenu :compact="collapsed" @show-profile-details="..." @show-tasks="..." />
    </template>
  </AppSidebar>
  <div class="app-main">
    <FilterBar />            <!-- former global bar, top of content column -->
    <main class="main-content"><router-view /></main>
  </div>
  <!-- modals stay here at the root -->
</div>
```

```css
.app-shell { display: flex; min-height: 100vh; background: var(--color-bg); }
.app-main { flex: 1; min-width: 0; display: flex; flex-direction: column; } /* min-width:0 stops wide tables from pushing the layout */
.main-content { width: 100%; max-width: var(--content-max-width); margin: 0 auto; padding: var(--space-8); }
```

`navItems` is a computed array (so i18n labels react to language changes):

```js
const navItems = computed(() => [
  { to: '/', label: t('nav.overview'), icon: 'grid' },
  { to: '/inventory', label: t('nav.inventory'), icon: 'box' },
  // ...one per link in the old nav, same order
])
```

## Utilities in the footer - things that break

- **Dropdown direction**: a menu positioned `top: 100%` now opens off the bottom of the
  screen. Switch to `bottom: 100%` (opens upward) or `left: 100%; bottom: 0` (opens to
  the right). In collapsed mode, opening to the right is usually the only option that
  fits.
- **Width**: in collapsed mode the footer is ~40px wide inside padding. Utilities
  that render a name + avatar need a compact mode (avatar only). If the component has
  no such prop, add one (a `compact` boolean) or hide its text with a class from the
  parent - don't fork the component.
- **Stacking**: dropdowns from the sidebar must sit above the content column:
  `z-index: var(--z-dropdown)` and make sure no ancestor in the sidebar has
  `overflow: hidden` that clips them (the nav list scrolls, the footer must not clip).
- **Global bars with `position: sticky; top: <old nav height>`**: reset `top` to 0
  now that there's no header above them.
