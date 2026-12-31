<template>
  <Teleport to="body">
    <div class="toast-container" aria-live="polite" aria-relevant="additions removals">
      <TransitionGroup name="toast-slide">
        <div
          v-for="toast in toasts"
          :key="toast.id"
          class="toast-item"
          :class="`toast-${toast.type}`"
          :role="toast.type === 'error' ? 'alert' : 'status'"
          :aria-live="toast.type === 'error' ? 'assertive' : 'polite'"
        >
          <span class="toast-icon" aria-hidden="true">
            <CheckCircle2 v-if="toast.type === 'success'" :size="18" />
            <AlertCircle v-else-if="toast.type === 'error'" :size="18" />
            <AlertTriangle v-else-if="toast.type === 'warning'" :size="18" />
            <Info v-else :size="18" />
          </span>

          <div class="toast-body">
            <div v-if="toast.title" class="toast-title">{{ toast.title }}</div>
            <div class="toast-message">{{ toast.message }}</div>
          </div>

          <button
            type="button"
            class="toast-close"
            aria-label="Fermer la notification"
            title="Fermer"
            @click="dismissToast(toast.id)"
          >
            <X :size="14" />
          </button>
        </div>
      </TransitionGroup>
    </div>
  </Teleport>
</template>

<script setup>
import { CheckCircle2, AlertCircle, AlertTriangle, Info, X } from '@lucide/vue'
import { useToast } from '../composables/useToast'

const { toasts, dismissToast } = useToast()
</script>

<style scoped>
.toast-container {
  position: fixed;
  bottom: 1.25rem;
  right: 1.25rem;
  z-index: 2000;
  display: flex;
  flex-direction: column;
  gap: 0.6rem;
  width: calc(100vw - 2.5rem);
  max-width: 360px;
  pointer-events: none;
}

.toast-item {
  pointer-events: auto;
  display: flex;
  align-items: flex-start;
  gap: 0.7rem;
  padding: 0.85rem 0.9rem;
  background: var(--bg-surface-2);
  border: 1px solid var(--border-default);
  border-left-width: 3px;
  border-radius: var(--radius-md);
  box-shadow: var(--shadow-popover);
  color: var(--text-main);
}

.toast-success {
  border-left-color: var(--emerald);
}

.toast-success .toast-icon {
  color: var(--emerald);
}

.toast-error {
  border-left-color: var(--rose);
}

.toast-error .toast-icon {
  color: var(--rose);
}

.toast-warning {
  border-left-color: var(--amber);
}

.toast-warning .toast-icon {
  color: var(--amber);
}

.toast-info {
  border-left-color: var(--primary);
}

.toast-info .toast-icon {
  color: var(--primary);
}

.toast-icon {
  flex-shrink: 0;
  display: inline-flex;
  align-items: center;
  margin-top: 1px;
}

.toast-body {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
  gap: 0.15rem;
}

.toast-title {
  font-size: 0.84rem;
  font-weight: 700;
  color: var(--text-main);
  line-height: 1.3;
}

.toast-message {
  font-size: 0.83rem;
  font-weight: 500;
  color: var(--text-main);
  line-height: 1.4;
  word-break: break-word;
}

.toast-title + .toast-message {
  color: var(--text-secondary);
  font-size: 0.79rem;
}

.toast-close {
  flex-shrink: 0;
  width: 24px;
  height: 24px;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  background: transparent;
  border: 1px solid transparent;
  border-radius: var(--radius-sm);
  color: var(--text-muted);
  cursor: pointer;
  margin: -2px -2px 0 0;
  transition: background var(--transition-fast), color var(--transition-fast);
}

.toast-close:hover {
  background: rgba(255, 255, 255, 0.08);
  color: var(--text-main);
}

.toast-close:focus-visible {
  outline: 2px solid var(--primary);
  outline-offset: 1px;
}

/* TransitionGroup animations */
.toast-slide-enter-active,
.toast-slide-leave-active {
  transition: transform 0.22s cubic-bezier(0.16, 1, 0.3, 1), opacity 0.2s ease;
}

.toast-slide-move {
  transition: transform 0.22s cubic-bezier(0.16, 1, 0.3, 1);
}

.toast-slide-enter-from {
  opacity: 0;
  transform: translateX(18px) scale(0.97);
}

.toast-slide-leave-to {
  opacity: 0;
  transform: translateX(18px) scale(0.97);
}
</style>
