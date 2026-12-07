const DEFAULT_API_BASE = import.meta.env.VITE_API_BASE || ''

/**
 * Load polity flag / coat-of-arms manifest from api-gateway.
 * Failures are non-fatal: the UI simply omits flags.
 * @param {string} [baseUrl]
 * @param {{ timeoutMs?: number }} [options]
 */
export async function fetchFlagManifest(baseUrl = DEFAULT_API_BASE, { timeoutMs = 5000 } = {}) {
  const url = `${String(baseUrl).replace(/\/$/, '')}/api/v1/flags/manifest`
  const controller = new AbortController()
  const timeout = setTimeout(() => controller.abort(), timeoutMs)
  try {
    const response = await fetch(url, { signal: controller.signal })
    if (!response.ok) {
      throw new Error(`Failed to load flag manifest: ${response.status}`)
    }
    return response.json()
  } finally {
    clearTimeout(timeout)
  }
}
