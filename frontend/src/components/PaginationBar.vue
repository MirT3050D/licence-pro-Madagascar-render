<template>
  <div v-if="total > 0" class="pb-bar" role="navigation" aria-label="Pagination">
    <div class="pb-info">
      <span class="pb-summary tabular-nums">
        Affichage <strong class="pb-num">{{ rangeStart }}–{{ rangeEnd }}</strong> sur
        <strong class="pb-num">{{ total }}</strong>
      </span>

      <label :for="pageSizeId" class="pb-size-control">
        <span class="pb-size-label">Par page</span>
        <select
          :id="pageSizeId"
          name="page-size"
          class="pb-select tabular-nums"
          :value="pageSize"
          aria-label="Nombre d'éléments par page"
          @change="handlePageSizeChange"
        >
          <option v-for="opt in pageSizeOptions" :key="opt" :value="opt">
            {{ opt }}
          </option>
        </select>
      </label>
    </div>

    <div v-if="totalPages > 1" class="pb-controls">
      <button
        type="button"
        class="pb-btn"
        :disabled="currentPage <= 1"
        aria-label="Page précédente"
        title="Page précédente"
        @click="goToPage(currentPage - 1)"
      >
        <ChevronLeft :size="15" />
        <span>Précédent</span>
      </button>

      <span class="pb-page-indicator tabular-nums">
        Page <strong class="pb-num">{{ currentPage }}</strong> / {{ totalPages }}
      </span>

      <button
        type="button"
        class="pb-btn"
        :disabled="currentPage >= totalPages"
        aria-label="Page suivante"
        title="Page suivante"
        @click="goToPage(currentPage + 1)"
      >
        <span>Suivant</span>
        <ChevronRight :size="15" />
      </button>
    </div>
  </div>
</template>

<script setup>
import { computed, useId } from 'vue'
import { ChevronLeft, ChevronRight } from '@lucide/vue'

const pageSizeId = useId()

const props = defineProps({
  total: {
    type: Number,
    required: true
  },
  page: {
    type: Number,
    default: 1
  },
  pageSize: {
    type: Number,
    default: 25
  },
  pageSizeOptions: {
    type: Array,
    default: () => [25, 50, 100]
  }
})

const emit = defineEmits(['update:page', 'update:pageSize'])

const totalPages = computed(() => {
  const safeSize = Math.max(1, props.pageSize || 25)
  return Math.max(1, Math.ceil(props.total / safeSize))
})

const currentPage = computed(() => {
  return Math.min(Math.max(1, props.page || 1), totalPages.value)
})

const rangeStart = computed(() => {
  if (props.total <= 0) return 0
  return (currentPage.value - 1) * props.pageSize + 1
})

const rangeEnd = computed(() => {
  if (props.total <= 0) return 0
  return Math.min(currentPage.value * props.pageSize, props.total)
})

function goToPage(target) {
  const clamped = Math.min(Math.max(1, target), totalPages.value)
  if (clamped !== props.page) {
    emit('update:page', clamped)
  }
}

function handlePageSizeChange(event) {
  const nextSize = Number(event.target.value)
  emit('update:pageSize', nextSize)
  emit('update:page', 1)
}
</script>

<style scoped>
.pb-bar {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 0.75rem 1.25rem;
  padding: 0.75rem 1rem;
  background: var(--bg-surface-1);
  border: 1px solid var(--border-subtle);
  border-radius: var(--radius-md);
}

.pb-info {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 0.75rem 1.25rem;
}

.pb-summary {
  font-size: 0.82rem;
  color: var(--text-secondary);
}

.pb-num {
  color: var(--text-main);
  font-weight: 600;
}

.tabular-nums {
  font-variant-numeric: tabular-nums;
}

.pb-size-control {
  display: inline-flex;
  align-items: center;
  gap: 0.45rem;
}

.pb-size-label {
  font-size: 0.78rem;
  color: var(--text-muted);
}

.pb-select {
  appearance: auto;
  background: var(--bg-surface-2);
  border: 1px solid var(--border-default);
  border-radius: var(--radius-sm);
  color: var(--text-main);
  font-family: inherit;
  font-size: 0.8rem;
  font-weight: 600;
  padding: 0.28rem 0.55rem;
  cursor: pointer;
  outline: none;
  transition: border-color var(--transition-fast);
}

.pb-select:hover {
  border-color: var(--border-active);
}

.pb-select:focus-visible {
  border-color: var(--primary);
  outline: 2px solid var(--primary-light);
  outline-offset: 1px;
}

.pb-controls {
  display: inline-flex;
  align-items: center;
  gap: 0.5rem;
}

.pb-page-indicator {
  font-size: 0.82rem;
  color: var(--text-secondary);
  padding: 0 0.35rem;
  white-space: nowrap;
}

.pb-btn {
  display: inline-flex;
  align-items: center;
  gap: 0.25rem;
  padding: 0.35rem 0.65rem;
  background: var(--bg-surface-2);
  border: 1px solid var(--border-default);
  border-radius: var(--radius-sm);
  color: var(--text-main);
  font-family: inherit;
  font-size: 0.8rem;
  font-weight: 600;
  cursor: pointer;
  transition: background var(--transition-fast), border-color var(--transition-fast), color var(--transition-fast);
}

.pb-btn:hover:not(:disabled) {
  background: rgba(255, 255, 255, 0.06);
  border-color: var(--primary);
  color: var(--primary);
}

.pb-btn:focus-visible {
  outline: 2px solid var(--primary);
  outline-offset: 1px;
}

.pb-btn:disabled {
  opacity: 0.4;
  cursor: not-allowed;
}
</style>
