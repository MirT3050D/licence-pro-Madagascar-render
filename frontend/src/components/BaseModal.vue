<template>
  <Teleport to="body">
    <Transition name="bm-fade">
      <div
        v-if="modelValue"
        class="bm-backdrop"
        @mousedown.self="handleBackdropClick"
        role="presentation"
      >
        <div
          class="bm-dialog"
          :class="`bm-size-${size}`"
          role="dialog"
          aria-modal="true"
          :aria-labelledby="titleId"
          :aria-describedby="subtitle ? subtitleId : undefined"
        >
          <!-- Sticky Header -->
          <div class="bm-header">
            <slot name="header">
              <div class="bm-header-text">
                <h3 v-if="title" :id="titleId" class="bm-title">{{ title }}</h3>
                <p v-if="subtitle" :id="subtitleId" class="bm-subtitle">{{ subtitle }}</p>
              </div>
              <button
                type="button"
                class="bm-close-btn"
                :disabled="persistent"
                aria-label="Fermer"
                title="Fermer"
                @click="requestClose"
              >
                <X :size="16" />
              </button>
            </slot>
          </div>

          <!-- Scrollable Body -->
          <div class="bm-body">
            <slot />
          </div>

          <!-- Optional Sticky Footer -->
          <div v-if="$slots.footer" class="bm-footer">
            <slot name="footer" />
          </div>
        </div>
      </div>
    </Transition>
  </Teleport>
</template>

<script setup>
import { watch, onBeforeUnmount, useId } from 'vue'
import { X } from '@lucide/vue'

const props = defineProps({
  modelValue: {
    type: Boolean,
    default: false
  },
  title: {
    type: String,
    default: ''
  },
  subtitle: {
    type: String,
    default: ''
  },
  size: {
    type: String,
    default: 'md',
    validator: (val) => ['sm', 'md', 'lg', 'xl'].includes(val)
  },
  closeOnBackdrop: {
    type: Boolean,
    default: true
  },
  closeOnEsc: {
    type: Boolean,
    default: true
  },
  persistent: {
    type: Boolean,
    default: false
  }
})

const emit = defineEmits(['update:modelValue', 'close'])

const uid = useId()
const titleId = `bm-title-${uid}`
const subtitleId = `bm-subtitle-${uid}`

function requestClose() {
  if (props.persistent) return
  emit('update:modelValue', false)
  emit('close')
}

function handleBackdropClick() {
  if (!props.closeOnBackdrop || props.persistent) return
  requestClose()
}

function handleKeydown(event) {
  if (event.key === 'Escape' && props.closeOnEsc && !props.persistent) {
    event.stopPropagation()
    requestClose()
  }
}

let isListening = false

function attachEscListener() {
  if (isListening) return
  document.addEventListener('keydown', handleKeydown)
  isListening = true
}

function detachEscListener() {
  if (!isListening) return
  document.removeEventListener('keydown', handleKeydown)
  isListening = false
}

watch(
  () => props.modelValue,
  (isOpen) => {
    if (isOpen) {
      attachEscListener()
    } else {
      detachEscListener()
    }
  },
  { immediate: true }
)

onBeforeUnmount(() => {
  detachEscListener()
})
</script>

<style scoped>
.bm-backdrop {
  position: fixed;
  inset: 0;
  z-index: 1000;
  background: var(--bg-backdrop);
  backdrop-filter: blur(4px);
  -webkit-backdrop-filter: blur(4px);
  padding: 1.25rem;
  display: flex;
  align-items: center;
  justify-content: center;
}

.bm-dialog {
  background: var(--bg-surface-2);
  border: 1px solid var(--border-default);
  border-radius: var(--radius-xl);
  box-shadow: var(--shadow-modal);
  max-height: 88vh;
  width: 100%;
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

.bm-size-sm {
  max-width: 440px;
}

.bm-size-md {
  max-width: 540px;
}

.bm-size-lg {
  max-width: 720px;
}

.bm-size-xl {
  max-width: 940px;
}

.bm-header {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 1rem;
  padding: 1.15rem 1.5rem;
  border-bottom: 1px solid var(--border-subtle);
  background: var(--bg-surface-2);
  flex-shrink: 0;
}

.bm-header-text {
  display: flex;
  flex-direction: column;
  gap: 0.2rem;
  min-width: 0;
  flex: 1;
}

.bm-title {
  margin: 0;
  font-size: 1.05rem;
  font-weight: 700;
  color: var(--text-main);
  line-height: 1.3;
  letter-spacing: -0.015em;
}

.bm-subtitle {
  margin: 0;
  font-size: 0.82rem;
  color: var(--text-secondary);
  line-height: 1.4;
}

.bm-close-btn {
  width: 30px;
  height: 30px;
  flex-shrink: 0;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  background: transparent;
  border: 1px solid transparent;
  border-radius: var(--radius-sm);
  color: var(--text-secondary);
  cursor: pointer;
  transition: background var(--transition-fast), color var(--transition-fast), border-color var(--transition-fast);
}

.bm-close-btn:hover:not(:disabled) {
  background: var(--bg-surface-3);
  color: var(--text-main);
  border-color: var(--border-subtle);
}

.bm-close-btn:focus-visible {
  outline: 2px solid var(--primary);
  outline-offset: 2px;
}

.bm-close-btn:disabled {
  opacity: 0.35;
  cursor: not-allowed;
}

.bm-body {
  flex: 1;
  overflow-y: auto;
  min-height: 0;
  padding: 1.25rem 1.5rem;
}

.bm-footer {
  background: var(--bg-surface-1);
  border-top: 1px solid var(--border-subtle);
  padding: 0.9rem 1.5rem;
  display: flex;
  align-items: center;
  justify-content: flex-end;
  gap: 0.65rem;
  flex-shrink: 0;
}

/* Fade + subtle scale transition */
.bm-fade-enter-active,
.bm-fade-leave-active {
  transition: opacity 0.18s ease;
}

.bm-fade-enter-active .bm-dialog,
.bm-fade-leave-active .bm-dialog {
  transition: transform 0.2s cubic-bezier(0.16, 1, 0.3, 1), opacity 0.18s ease;
}

.bm-fade-enter-from,
.bm-fade-leave-to {
  opacity: 0;
}

.bm-fade-enter-from .bm-dialog,
.bm-fade-leave-to .bm-dialog {
  opacity: 0;
  transform: scale(0.96) translateY(6px);
}
</style>
