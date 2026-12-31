<template>
  <BaseModal
    :model-value="modelValue"
    :title="title"
    size="sm"
    :persistent="loading"
    :close-on-backdrop="!loading"
    :close-on-esc="!loading"
    @update:model-value="onModelUpdate"
    @close="onClose"
  >
    <div class="cd-content">
      <div class="cd-icon-badge" :class="`cd-icon-${variant}`" aria-hidden="true">
        <AlertTriangle v-if="variant === 'danger'" :size="20" />
        <Info v-else :size="20" />
      </div>

      <div class="cd-text-wrap">
        <p v-if="message" class="cd-message">{{ message }}</p>
        <div v-if="$slots.default" class="cd-extra">
          <slot />
        </div>
      </div>
    </div>

    <template #footer>
      <button
        type="button"
        class="btn btn-secondary"
        :disabled="loading"
        @click="onCancel"
      >
        {{ cancelText }}
      </button>
      <button
        type="button"
        class="btn"
        :class="variant === 'danger' ? 'btn-danger' : 'btn-primary'"
        :disabled="loading || disableConfirm"
        @click="onConfirm"
      >
        <span v-if="loading" class="cd-spinner" aria-hidden="true"></span>
        <span>{{ confirmText }}</span>
      </button>
    </template>
  </BaseModal>
</template>

<script setup>
import BaseModal from './BaseModal.vue'
import { AlertTriangle, Info } from '@lucide/vue'

const props = defineProps({
  modelValue: {
    type: Boolean,
    default: false
  },
  title: {
    type: String,
    default: 'Confirmation'
  },
  message: {
    type: String,
    default: ''
  },
  confirmText: {
    type: String,
    default: 'Confirmer'
  },
  cancelText: {
    type: String,
    default: 'Annuler'
  },
  variant: {
    type: String,
    default: 'danger',
    validator: (val) => ['danger', 'primary'].includes(val)
  },
  loading: {
    type: Boolean,
    default: false
  },
  disableConfirm: {
    type: Boolean,
    default: false
  }
})

const emit = defineEmits(['update:modelValue', 'confirm', 'cancel'])

function onModelUpdate(val) {
  emit('update:modelValue', val)
}

function onClose() {
  emit('cancel')
}

function onCancel() {
  if (props.loading) return
  emit('update:modelValue', false)
  emit('cancel')
}

function onConfirm() {
  if (props.loading || props.disableConfirm) return
  emit('confirm')
}
</script>

<style scoped>
.cd-content {
  display: flex;
  align-items: flex-start;
  gap: 1rem;
}

.cd-icon-badge {
  width: 40px;
  height: 40px;
  flex-shrink: 0;
  border-radius: var(--radius-md);
  display: flex;
  align-items: center;
  justify-content: center;
}

.cd-icon-danger {
  background: var(--rose-bg);
  color: var(--rose);
  border: 1px solid rgba(244, 63, 94, 0.28);
}

.cd-icon-primary {
  background: var(--primary-light);
  color: var(--primary);
  border: 1px solid rgba(0, 210, 255, 0.28);
}

.cd-text-wrap {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
  gap: 0.75rem;
}

.cd-message {
  margin: 0;
  font-size: 0.9rem;
  color: var(--text-secondary);
  line-height: 1.55;
}

.cd-extra {
  font-size: 0.85rem;
  color: var(--text-main);
}

.cd-spinner {
  width: 14px;
  height: 14px;
  border-radius: var(--radius-full);
  border: 2px solid currentColor;
  border-right-color: transparent;
  animation: cd-spin 0.65s linear infinite;
}

@keyframes cd-spin {
  to {
    transform: rotate(360deg);
  }
}
</style>
