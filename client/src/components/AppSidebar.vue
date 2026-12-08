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
        :aria-label="itemLabel(item)"
        :title="collapsed ? item.label : undefined"
      >
        <svg class="nav-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor"
             stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
          <path v-for="(d, i) in icons[item.icon]" :key="i" :d="d" />
        </svg>
        <span v-if="!collapsed" class="nav-label">{{ item.label }}</span>
        <span v-if="item.badge > 0" class="nav-badge" aria-hidden="true">{{ item.badge }}</span>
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
  items: { type: Array, required: true },
  brandName: { type: String, required: true },
  brandSubtitle: { type: String, default: '' }
})
const emit = defineEmits(['update:collapsed'])

const STORAGE_KEY = 'sidebar-collapsed'
const route = useRoute()
const brandInitial = computed(() => props.brandName.charAt(0).toUpperCase())

const stored = localStorage.getItem(STORAGE_KEY)
const narrow = window.matchMedia('(max-width: 1023px)')
const collapsed = ref(stored !== null ? stored === 'true' : narrow.matches)

// Crossing the breakpoint resets to that viewport's default (icon rail when narrow)
const onViewportChange = (e) => {
  localStorage.removeItem(STORAGE_KEY)
  collapsed.value = e.matches
}
onMounted(() => narrow.addEventListener('change', onViewportChange))
onBeforeUnmount(() => narrow.removeEventListener('change', onViewportChange))

// Persist only an explicit override of the viewport default
const toggle = () => {
  collapsed.value = !collapsed.value
  if (collapsed.value === narrow.matches) localStorage.removeItem(STORAGE_KEY)
  else localStorage.setItem(STORAGE_KEY, String(collapsed.value))
}
watch(collapsed, (v) => emit('update:collapsed', v), { immediate: true })

const itemLabel = (item) => {
  if (item.badge > 0) return `${item.label}, ${item.badgeLabel || item.badge}`
  return collapsed.value ? item.label : undefined
}

const isActive = (item) =>
  item.to === '/' ? route.path === '/' : route.path === item.to || route.path.startsWith(item.to + '/')

const icons = {
  grid: ['M4 4h7v7H4z', 'M13 4h7v7h-7z', 'M4 13h7v7H4z', 'M13 13h7v7h-7z'],
  box: ['M21 8 12 3 3 8v8l9 5 9-5z', 'M3 8l9 5 9-5', 'M12 13v8'],
  receipt: ['M6 3h12v18l-3-2-3 2-3-2-3 2z', 'M9 8h6', 'M9 12h6'],
  wallet: ['M3 7h18v12H3z', 'M3 7l2-3h12l2 3', 'M16 13h2'],
  trend: ['M3 17l6-6 4 4 8-8', 'M15 7h6v6'],
  restock: ['M20 12a8 8 0 0 1-14 5.3', 'M4 12a8 8 0 0 1 14-5.3', 'M18 3v4h-4', 'M6 21v-4h4'],
  chart: ['M4 20V10', 'M10 20V4', 'M16 20v-7', 'M22 20H2']
}
</script>

<style scoped>
.sidebar {
  position: sticky;
  top: 0;
  flex: none;
  height: 100vh;
  width: var(--sidebar-width);
  display: flex;
  flex-direction: column;
  background: var(--color-surface);
  border-right: 1px solid var(--color-border);
  z-index: var(--z-sidebar);
  transition: width var(--transition-fast);
}
.sidebar.collapsed { width: var(--sidebar-width-collapsed); }

.sidebar-brand {
  display: flex;
  align-items: center;
  gap: var(--space-3);
  height: 64px;
  flex: none;
  padding: 0 var(--space-4);
  border-bottom: 1px solid var(--color-border);
}
.brand-mark {
  flex: none;
  width: 32px;
  height: 32px;
  display: grid;
  place-items: center;
  border-radius: var(--radius-md);
  background: var(--color-text);
  color: var(--color-surface);
  font-weight: 600;
  font-size: var(--text-sm);
}
.brand-text { display: flex; flex-direction: column; min-width: 0; }
.brand-name {
  font-weight: 600;
  font-size: var(--text-sm);
  color: var(--color-text);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
.brand-subtitle {
  font-size: var(--text-xs);
  color: var(--color-text-muted);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.sidebar-nav {
  flex: 1;
  overflow-y: auto;
  padding: var(--space-3);
  display: flex;
  flex-direction: column;
  gap: var(--space-1);
}
.nav-item {
  display: flex;
  align-items: center;
  gap: var(--space-3);
  height: 36px;
  padding: 0 var(--space-3);
  border-radius: var(--radius-md);
  color: var(--color-text-secondary);
  font-size: var(--text-sm);
  font-weight: 500;
  text-decoration: none;
  white-space: nowrap;
  transition: background var(--transition-fast), color var(--transition-fast);
}
.nav-item:hover { background: var(--color-surface-muted); color: var(--color-text); }
.nav-item.active { background: var(--color-primary-subtle); color: var(--color-primary); }
.nav-item:focus-visible,
.collapse-toggle:focus-visible { outline: 2px solid var(--color-primary); outline-offset: 2px; }
.nav-item { position: relative; }
.nav-label { flex: 1; min-width: 0; overflow: hidden; text-overflow: ellipsis; }
.nav-badge {
  flex: none;
  min-width: 20px;
  height: 20px;
  padding: 0 6px;
  display: grid;
  place-items: center;
  border-radius: 999px;
  background: var(--color-danger);
  color: #fff;
  font-size: var(--text-xs);
  font-weight: 600;
  line-height: 1;
}
.collapsed .nav-badge {
  position: absolute;
  top: 2px;
  right: 2px;
  min-width: 16px;
  height: 16px;
  padding: 0 4px;
  font-size: 10px;
}
.nav-icon { flex: none; width: 20px; height: 20px; }
.collapsed .nav-item { justify-content: center; padding: 0; }
.collapsed .sidebar-brand { justify-content: center; padding: 0; }

/* Footer must not clip dropdowns that open upward / to the right */
.sidebar-footer {
  flex: none;
  border-top: 1px solid var(--color-border);
  padding: var(--space-3);
  display: flex;
  flex-direction: column;
  gap: var(--space-2);
}
.collapsed .sidebar-footer { align-items: center; }
.collapse-toggle {
  align-self: flex-end;
  width: 32px;
  height: 32px;
  display: grid;
  place-items: center;
  border: 1px solid var(--color-border);
  border-radius: var(--radius-md);
  background: var(--color-surface);
  color: var(--color-text-muted);
  cursor: pointer;
}
.collapse-toggle:hover { background: var(--color-surface-muted); color: var(--color-text); }
.collapse-toggle svg { width: 16px; height: 16px; }
.collapsed .collapse-toggle { align-self: center; }

@media (prefers-reduced-motion: reduce) {
  .sidebar, .nav-item { transition: none; }
}
</style>
