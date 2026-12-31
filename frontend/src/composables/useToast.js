import { ref } from 'vue'

const MAX_VISIBLE_TOASTS = 3
const DEFAULT_DURATION = 3500
const ERROR_DURATION = 5000

const toasts = ref([])
const timers = new Map()
let nextToastId = 1

function clearToastTimer(id) {
  const timerId = timers.get(id)
  if (timerId !== undefined) {
    clearTimeout(timerId)
    timers.delete(id)
  }
}

function dismissToast(id) {
  clearToastTimer(id)
  const index = toasts.value.findIndex((t) => t.id === id)
  if (index !== -1) {
    toasts.value.splice(index, 1)
  }
}

function showToast(optionsOrMessage, type = 'info', duration) {
  const isObject = typeof optionsOrMessage === 'object' && optionsOrMessage !== null
  const resolvedType = isObject ? (optionsOrMessage.type || 'info') : type
  const resolvedMessage = isObject ? (optionsOrMessage.message || '') : String(optionsOrMessage ?? '')
  const resolvedTitle = isObject ? (optionsOrMessage.title || '') : ''
  const defaultMs = resolvedType === 'error' ? ERROR_DURATION : DEFAULT_DURATION
  const resolvedDuration = isObject
    ? (optionsOrMessage.duration ?? defaultMs)
    : (duration ?? defaultMs)

  const id = nextToastId++
  const toast = {
    id,
    type: resolvedType,
    title: resolvedTitle,
    message: resolvedMessage,
    duration: resolvedDuration
  }

  while (toasts.value.length >= MAX_VISIBLE_TOASTS) {
    const oldest = toasts.value.shift()
    if (oldest) {
      clearToastTimer(oldest.id)
    }
  }

  toasts.value.push(toast)

  if (resolvedDuration > 0) {
    const timerId = setTimeout(() => {
      dismissToast(id)
    }, resolvedDuration)
    timers.set(id, timerId)
  }

  return id
}

function success(message, duration) {
  return showToast(message, 'success', duration ?? DEFAULT_DURATION)
}

function error(message, duration) {
  return showToast(message, 'error', duration ?? ERROR_DURATION)
}

function warning(message, duration) {
  return showToast(message, 'warning', duration ?? DEFAULT_DURATION)
}

function info(message, duration) {
  return showToast(message, 'info', duration ?? DEFAULT_DURATION)
}

export function useToast() {
  return {
    toasts,
    showToast,
    dismissToast,
    success,
    error,
    warning,
    info
  }
}
