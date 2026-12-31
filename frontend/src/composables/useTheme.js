import { ref, computed, watch } from 'vue'

const STORAGE_KEY = 'lp_theme'
const VALID_MODES = ['dark', 'light', 'system']

function readStoredMode() {
  try {
    const stored = typeof window !== 'undefined' ? window.localStorage.getItem(STORAGE_KEY) : null
    return VALID_MODES.includes(stored) ? stored : 'dark'
  } catch {
    return 'dark'
  }
}

const mediaQuery =
  typeof window !== 'undefined' && typeof window.matchMedia === 'function'
    ? window.matchMedia('(prefers-color-scheme: dark)')
    : null

const themeMode = ref(readStoredMode())
const systemPrefersDark = ref(mediaQuery ? mediaQuery.matches : true)

const resolvedTheme = computed(() => {
  if (themeMode.value === 'system') {
    return systemPrefersDark.value ? 'dark' : 'light'
  }
  return themeMode.value
})

const isLight = computed(() => resolvedTheme.value === 'light')

function applyTheme(theme) {
  if (typeof document !== 'undefined' && document.documentElement) {
    document.documentElement.dataset.theme = theme
  }
}

applyTheme(resolvedTheme.value)

watch(resolvedTheme, (theme) => {
  applyTheme(theme)
})

if (mediaQuery) {
  const handleMediaChange = (event) => {
    systemPrefersDark.value = event.matches
  }
  if (typeof mediaQuery.addEventListener === 'function') {
    mediaQuery.addEventListener('change', handleMediaChange)
  } else if (typeof mediaQuery.addListener === 'function') {
    mediaQuery.addListener(handleMediaChange)
  }
}

function setTheme(mode) {
  const next = VALID_MODES.includes(mode) ? mode : 'dark'
  themeMode.value = next
  try {
    if (typeof window !== 'undefined') {
      window.localStorage.setItem(STORAGE_KEY, next)
    }
  } catch {
    // Ignore storage errors (private mode, quota, etc.)
  }
}

function cycleTheme() {
  const order = ['dark', 'light', 'system']
  const idx = order.indexOf(themeMode.value)
  setTheme(order[(idx + 1) % order.length])
}

export function useTheme() {
  return {
    themeMode,
    resolvedTheme,
    isLight,
    setTheme,
    cycleTheme,
  }
}
