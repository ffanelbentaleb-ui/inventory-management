<script setup>
import { ref, reactive, computed, watch, onMounted, onBeforeUnmount } from 'vue'
import { api } from '../api'
import { useI18n } from '../composables/useI18n'
import { formatCurrency, convertAmount } from '../utils/currency'

const { t, currentLocale, currentCurrency, translateProductName, translateWarehouse } = useI18n()

const DEFAULT_BUDGET = 20000
const FALLBACK_MAX = 50000

const budget = ref(DEFAULT_BUDGET)
const recommendation = ref(null)
const loading = ref(true)
const loadError = ref(null)
const submitting = ref(false)
const submitError = ref(null)
const successOrder = ref(null)

// Edits keyed by sku: { checked, quantity }
const edits = reactive({})

const items = computed(() => recommendation.value?.items ?? [])

const sliderMax = computed(() => {
  const max = recommendation.value?.max_budget
  if (!max || max <= 0) return FALLBACK_MAX
  return Math.ceil(max / 1000) * 1000
})

// Number input works in the displayed currency; budget itself is always USD
const budgetDisplayValue = computed({
  get: () => convertAmount(budget.value, currentCurrency.value),
  set: (val) => {
    const num = Number(val)
    if (!Number.isFinite(num) || num < 0) return
    const rate = currentCurrency.value === 'JPY' ? convertAmount(1, 'JPY') : 1
    budget.value = Math.round(num / rate)
  }
})

const isValidQty = (q) => Number.isInteger(q) && q >= 1

const rows = computed(() =>
  items.value.map(item => {
    const edit = edits[item.sku] || { checked: false, quantity: item.recommended_quantity }
    const qty = Number(edit.quantity)
    const valid = isValidQty(qty)
    return {
      ...item,
      checked: edit.checked,
      quantity: edit.quantity,
      valid,
      lineTotal: valid ? qty * item.unit_cost : 0
    }
  })
)

const selectedRows = computed(() => rows.value.filter(r => r.checked))
const selectedTotal = computed(() => selectedRows.value.reduce((sum, r) => sum + r.lineTotal, 0))
const remaining = computed(() => budget.value - selectedTotal.value)
const hasInvalidQty = computed(() => selectedRows.value.some(r => !r.valid))
const overBudget = computed(() => selectedTotal.value > budget.value)

const canSubmit = computed(() =>
  selectedRows.value.length > 0 && !hasInvalidQty.value && !overBudget.value && !submitting.value
)

const money = (usd) => formatCurrency(usd, currentCurrency.value)

const formatDate = (dateString) => {
  const d = new Date(dateString)
  if (!dateString || isNaN(d.getTime())) return '-'
  const locale = currentLocale.value === 'ja' ? 'ja-JP' : 'en-US'
  return d.toLocaleDateString(locale, { year: 'numeric', month: 'short', day: 'numeric' })
}

let requestSeq = 0
const loadRecommendations = async () => {
  const seq = ++requestSeq
  loading.value = true
  loadError.value = null
  try {
    const data = await api.getRestockRecommendations(budget.value)
    if (seq !== requestSeq) return
    recommendation.value = data
    for (const key of Object.keys(edits)) delete edits[key]
    for (const item of data.items) {
      edits[item.sku] = { checked: true, quantity: item.recommended_quantity }
    }
  } catch (err) {
    if (seq !== requestSeq) return
    loadError.value = err.response?.data?.detail || t('restocking.error')
    console.error(err)
  } finally {
    if (seq === requestSeq) loading.value = false
  }
}

let debounceTimer = null
watch(budget, () => {
  clearTimeout(debounceTimer)
  debounceTimer = setTimeout(loadRecommendations, 250)
})

const setQuantity = (sku, event) => {
  const raw = event.target.value
  if (edits[sku]) edits[sku].quantity = raw === '' ? NaN : Number(raw)
}

const placeOrder = async () => {
  if (!canSubmit.value) return
  submitting.value = true
  submitError.value = null
  successOrder.value = null
  try {
    const order = await api.createRestockOrder({
      budget: budget.value,
      items: selectedRows.value.map(r => ({ sku: r.sku, quantity: Number(r.quantity) }))
    })
    successOrder.value = order
    await loadRecommendations()
  } catch (err) {
    const detail = err.response?.data?.detail
    submitError.value = typeof detail === 'string' ? detail : t('restocking.submitError')
    console.error(err)
  } finally {
    submitting.value = false
  }
}

onMounted(loadRecommendations)
onBeforeUnmount(() => clearTimeout(debounceTimer))
</script>

<template>
  <div class="restocking">
    <div class="page-header">
      <h2>{{ t('restocking.title') }}</h2>
      <p>{{ t('restocking.description') }}</p>
    </div>

    <div class="stats-grid">
      <div class="stat-card budget-card">
        <div class="stat-label">{{ t('restocking.budget') }}</div>
        <div class="stat-value">{{ money(budget) }}</div>
        <input
          v-model.number="budget"
          type="range"
          min="0"
          :max="sliderMax"
          step="500"
          class="budget-slider"
          :aria-label="t('restocking.budgetSlider')"
        />
        <input
          v-model.number="budgetDisplayValue"
          type="number"
          min="0"
          class="budget-input"
          :aria-label="t('restocking.budgetInput')"
        />
      </div>
      <div class="stat-card">
        <div class="stat-label">{{ t('restocking.selectedTotal') }}</div>
        <div class="stat-value">{{ money(selectedTotal) }}</div>
      </div>
      <div :class="['stat-card', { danger: remaining < 0 }]">
        <div class="stat-label">{{ t('restocking.remaining') }}</div>
        <div class="stat-value">{{ money(remaining) }}</div>
      </div>
      <div class="stat-card">
        <div class="stat-label">{{ t('restocking.itemsSelected') }}</div>
        <div class="stat-value">{{ selectedRows.length }}</div>
      </div>
    </div>

    <div v-if="successOrder" class="success-banner">
      {{ t('restocking.success', { orderNumber: successOrder.order_number, date: formatDate(successOrder.expected_delivery) }) }}
      <router-link to="/orders">{{ t('restocking.viewOrders') }}</router-link>
    </div>
    <div v-if="submitError" class="error">{{ submitError }}</div>
    <div v-if="loadError" class="error">{{ loadError }}</div>

    <div class="card">
      <div class="card-header">
        <h3 class="card-title">{{ t('restocking.recommendations') }} ({{ items.length }})</h3>
        <button type="button" class="primary-btn" :disabled="!canSubmit" @click="placeOrder">
          {{ submitting ? t('restocking.placing') : t('restocking.placeOrder') }}
        </button>
      </div>
      <div v-if="overBudget" class="warning-note">{{ t('restocking.overBudget') }}</div>
      <div v-else-if="hasInvalidQty" class="warning-note">{{ t('restocking.invalidQuantity') }}</div>

      <div v-if="loading && !recommendation" class="loading">{{ t('common.loading') }}</div>
      <div v-else-if="!loading && !loadError && items.length === 0" class="empty-state">
        {{ t('restocking.empty') }}
      </div>
      <div v-else class="table-container" :class="{ stale: loading }">
        <table>
          <thead>
            <tr>
              <th>{{ t('restocking.table.select') }}</th>
              <th>{{ t('restocking.table.sku') }}</th>
              <th>{{ t('restocking.table.item') }}</th>
              <th>{{ t('restocking.table.category') }}</th>
              <th>{{ t('restocking.table.trend') }}</th>
              <th class="num">{{ t('restocking.table.onHand') }}</th>
              <th class="num">{{ t('restocking.table.forecast') }}</th>
              <th class="num">{{ t('restocking.table.shortfall') }}</th>
              <th class="num">{{ t('restocking.table.unitCost') }}</th>
              <th class="num">{{ t('restocking.table.quantity') }}</th>
              <th class="num">{{ t('restocking.table.lineTotal') }}</th>
              <th class="num">{{ t('restocking.table.leadTime') }}</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="row in rows" :key="row.sku" :class="{ unselected: !row.checked }">
              <td>
                <input
                  v-model="edits[row.sku].checked"
                  type="checkbox"
                  :aria-label="`${t('restocking.table.select')} ${row.sku}`"
                />
              </td>
              <td><strong>{{ row.sku }}</strong></td>
              <td>
                {{ translateProductName(row.name) }}
                <div class="sub-text">{{ translateWarehouse(row.warehouse) }}</div>
              </td>
              <td>{{ row.category }}</td>
              <td><span :class="['badge', row.trend]">{{ t(`trends.${row.trend}`) }}</span></td>
              <td class="num">{{ row.quantity_on_hand }}</td>
              <td class="num">{{ row.forecasted_demand }}</td>
              <td class="num">{{ row.shortfall }}</td>
              <td class="num">{{ money(row.unit_cost) }}</td>
              <td class="num">
                <input
                  :value="row.quantity"
                  type="number"
                  min="1"
                  step="1"
                  :class="['qty-input', { invalid: !row.valid }]"
                  :aria-label="`${t('restocking.table.quantity')} ${row.sku}`"
                  @input="setQuantity(row.sku, $event)"
                />
              </td>
              <td class="num">{{ row.valid ? money(row.lineTotal) : '-' }}</td>
              <td class="num">{{ t('restocking.leadTimeDays', { days: row.lead_time_days }) }}</td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>
  </div>
</template>

<style scoped>
.budget-slider {
  width: 100%;
  margin: var(--space-3) 0 var(--space-2);
  -webkit-appearance: none;
  appearance: none;
  height: 6px;
  border-radius: var(--space-1);
  background: var(--color-border);
  outline: none;
}

.budget-slider::-webkit-slider-thumb {
  -webkit-appearance: none;
  appearance: none;
  width: 18px;
  height: 18px;
  border-radius: 50%;
  background: var(--color-text);
  border: 2px solid white;
  box-shadow: 0 1px 3px rgba(15, 23, 42, 0.4);
  cursor: pointer;
}

.budget-slider::-moz-range-thumb {
  width: 14px;
  height: 14px;
  border-radius: 50%;
  background: var(--color-text);
  border: 2px solid white;
  cursor: pointer;
}

.budget-slider:focus-visible {
  box-shadow: 0 0 0 3px rgba(100, 116, 139, 0.3);
}

.budget-input,
.qty-input {
  border: 1px solid var(--color-border);
  border-radius: var(--space-2);
  padding: var(--space-2) var(--space-2);
  font-size: 0.875rem;
  color: var(--color-text);
  background: var(--color-surface);
}

.budget-input {
  width: 100%;
  box-sizing: border-box;
}

.qty-input {
  width: 80px;
  text-align: right;
}

.qty-input.invalid {
  border-color: #dc2626;
  background: #fef2f2;
}

.primary-btn {
  background: var(--color-text);
  color: white;
  border: 1px solid var(--color-text);
  border-radius: var(--space-2);
  padding: var(--space-2) var(--space-5);
  font-size: 0.875rem;
  font-weight: 600;
  cursor: pointer;
  transition: background 0.2s;
}

.primary-btn:hover:not(:disabled) {
  background: #1e293b;
}

.primary-btn:disabled {
  background: var(--color-border);
  border-color: var(--color-border);
  color: var(--color-text-muted);
  cursor: not-allowed;
}

.success-banner {
  background: #f0fdf4;
  border: 1px solid #bbf7d0;
  color: #166534;
  padding: var(--space-4);
  border-radius: var(--space-2);
  margin: var(--space-4) 0;
  font-size: 0.938rem;
  display: flex;
  gap: var(--space-4);
  flex-wrap: wrap;
  align-items: center;
}

.success-banner a {
  color: var(--color-text);
  font-weight: 600;
  text-decoration: underline;
}

.warning-note {
  padding: var(--space-3) var(--space-5);
  background: #fffbeb;
  border-bottom: 1px solid #fde68a;
  color: #92400e;
  font-size: 0.875rem;
}

.empty-state {
  padding: var(--space-8);
  text-align: center;
  color: var(--color-text-muted);
}

.num {
  text-align: right;
  white-space: nowrap;
}

.sub-text {
  font-size: 0.75rem;
  color: var(--color-text-muted);
}

tr.unselected td {
  color: #94a3b8;
}

.stale {
  opacity: 0.6;
  transition: opacity 0.15s;
}
</style>
