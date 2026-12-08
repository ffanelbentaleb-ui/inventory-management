<template>
  <section v-if="!loading && alerts.total > 0" class="stock-alerts" role="status">
    <div class="alerts-head">
      <span class="alerts-title">{{ title }}</span>
      <span v-if="alerts.critical > 0" class="badge badge-critical">{{ t('stockAlerts.critical', { count: alerts.critical }) }}</span>
      <span v-if="alerts.low > 0" class="badge badge-low">{{ t('stockAlerts.low', { count: alerts.low }) }}</span>
      <button
        type="button"
        class="toggle"
        :aria-expanded="expanded"
        aria-controls="stock-alerts-list"
        @click="expanded = !expanded"
      >{{ expanded ? t('stockAlerts.hide') : t('stockAlerts.show') }}</button>
    </div>

    <div v-if="expanded" id="stock-alerts-list" class="alerts-body">
      <ul class="alerts-list">
        <li v-for="item in topItems" :key="item.id" class="alert-row">
          <span class="dot" :class="'dot-' + item.severity" aria-hidden="true"></span>
          <span class="item-name">{{ translateProductName(item.name) }}</span>
          <span class="item-meta">{{ item.sku }} &middot; {{ translateWarehouse(item.warehouse) }}</span>
          <span class="item-qty">
            {{ t('stockAlerts.onHand') }} {{ item.quantity_on_hand }} / {{ t('stockAlerts.reorderPoint') }} {{ item.reorder_point }}
          </span>
        </li>
      </ul>
      <div class="alerts-foot">
        <span v-if="alerts.total > topItems.length" class="foot-note">
          {{ t('stockAlerts.viewAll', { shown: topItems.length, total: alerts.total }) }}
        </span>
        <router-link to="/restocking" class="restock-link">{{ t('stockAlerts.restock') }}</router-link>
      </div>
    </div>
  </section>
</template>

<script>
import { ref, computed, onMounted, watch } from 'vue'
import { api } from '../api'
import { useFilters } from '../composables/useFilters'
import { useI18n } from '../composables/useI18n'

export default {
  name: 'StockAlertsBanner',
  setup() {
    const { t, translateProductName, translateWarehouse } = useI18n()
    const { selectedLocation, selectedCategory, getCurrentFilters } = useFilters()

    const alerts = ref({ total: 0, critical: 0, low: 0, items: [] })
    const loading = ref(true)
    const expanded = ref(false)
    let requestId = 0

    const load = async () => {
      const current = ++requestId
      try {
        const data = await api.getStockAlerts(getCurrentFilters())
        if (current !== requestId) return
        alerts.value = {
          total: data?.total || 0,
          critical: data?.critical || 0,
          low: data?.low || 0,
          items: Array.isArray(data?.items) ? data.items : []
        }
      } catch (err) {
        if (current !== requestId) return
        alerts.value = { total: 0, critical: 0, low: 0, items: [] }
        console.error('Failed to load stock alerts:', err)
      } finally {
        if (current === requestId) loading.value = false
      }
    }

    const topItems = computed(() => alerts.value.items.slice(0, 5))
    const title = computed(() =>
      alerts.value.total === 1
        ? t('stockAlerts.titleOne')
        : t('stockAlerts.title', { count: alerts.value.total })
    )

    onMounted(load)
    watch([selectedLocation, selectedCategory], load)

    return { t, translateProductName, translateWarehouse, alerts, loading, expanded, topItems, title }
  }
}
</script>

<style scoped>
.stock-alerts {
  background: var(--color-danger-subtle);
  border: 1px solid var(--color-border);
  border-left: 3px solid var(--color-danger);
  border-radius: var(--radius-md);
  padding: var(--space-3) var(--space-4);
  margin-bottom: var(--space-4);
}
.alerts-head { display: flex; align-items: center; flex-wrap: wrap; gap: var(--space-2); }
.alerts-title { font-size: var(--text-sm); font-weight: 600; color: var(--color-text); margin-right: var(--space-2); }
.badge {
  font-size: var(--text-xs);
  font-weight: 600;
  padding: 2px var(--space-2);
  border-radius: 999px;
  white-space: nowrap;
}
.badge-critical { background: var(--color-danger); color: #fff; }
.badge-low { background: var(--color-warning-subtle); color: var(--color-warning); border: 1px solid var(--color-warning); }
.toggle {
  margin-left: auto;
  background: none;
  border: none;
  padding: var(--space-1) var(--space-2);
  font-size: var(--text-sm);
  color: var(--color-primary);
  cursor: pointer;
  border-radius: var(--radius-sm);
}
.toggle:hover { text-decoration: underline; }
.toggle:focus-visible, .restock-link:focus-visible { outline: 2px solid var(--color-primary); outline-offset: 2px; }
.alerts-body { margin-top: var(--space-3); }
.alerts-list { list-style: none; margin: 0; padding: 0; display: flex; flex-direction: column; }
.alert-row {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: var(--space-2) var(--space-3);
  padding: var(--space-2) 0;
  border-top: 1px solid var(--color-border);
  font-size: var(--text-sm);
}
.dot { flex: none; width: 8px; height: 8px; border-radius: 50%; }
.dot-critical { background: var(--color-danger); }
.dot-low { background: var(--color-warning); }
.item-name { font-weight: 500; color: var(--color-text); }
.item-meta { color: var(--color-text-muted); }
.item-qty { margin-left: auto; color: var(--color-text-secondary); font-variant-numeric: tabular-nums; }
.alerts-foot { display: flex; align-items: center; justify-content: space-between; gap: var(--space-3); padding-top: var(--space-2); border-top: 1px solid var(--color-border); }
.foot-note { font-size: var(--text-xs); color: var(--color-text-muted); }
.restock-link { margin-left: auto; font-size: var(--text-sm); font-weight: 600; color: var(--color-primary); text-decoration: none; }
.restock-link:hover { text-decoration: underline; }
</style>
