const NBSP = '\u00A0'
const MINUS = '−'

function groupThousands(absInt) {
  return String(absInt).replace(/\B(?=(\d{3})+(?!\d))/g, NBSP)
}

/**
 * Format an integer amount in Malagasy Ariary using regular NBSP (\u00A0)
 * thousand separators and a typographic minus sign for negatives.
 * Example: 5224000 -> "5\u00A0224\u00A0000\u00A0Ar", -15000 -> "−15\u00A0000\u00A0Ar"
 */
export function formatAriary(value) {
  const num = Number(value)
  const rounded = Number.isFinite(num) ? Math.round(num) : 0
  const sign = rounded < 0 ? MINUS : ''
  const grouped = groupThousands(Math.abs(rounded))
  return `${sign}${grouped}${NBSP}Ar`
}

/**
 * Format an integer count using regular NBSP (\u00A0) thousand separators.
 */
export function formatNumber(value) {
  const num = Number(value)
  const rounded = Number.isFinite(num) ? Math.round(num) : 0
  const sign = rounded < 0 ? MINUS : ''
  const grouped = groupThousands(Math.abs(rounded))
  return `${sign}${grouped}`
}

/**
 * Safely normalize a user-provided URL to http/https only.
 * Blocks dangerous schemes (javascript:, data:, vbscript:) and prepends
 * https:// only when no scheme is present. Returns parsed href or null.
 */
export function safeHttpUrl(url) {
  if (typeof url !== 'string') return null
  const trimmed = url.trim()
  if (!trimmed) return null

  if (/^(javascript|data|vbscript)\s*:/i.test(trimmed)) {
    return null
  }

  const hasScheme = /^[a-zA-Z][a-zA-Z\d+\-.]*:/.test(trimmed)
  const candidate = hasScheme ? trimmed : `https://${trimmed}`

  try {
    const parsed = new URL(candidate)
    if (parsed.protocol !== 'http:' && parsed.protocol !== 'https:') {
      return null
    }
    return parsed.href
  } catch {
    return null
  }
}
