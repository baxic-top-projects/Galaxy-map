const DEFAULT_API_BASE = import.meta.env.VITE_API_BASE || ''

/**
 * Load polity hymn manifest from api-gateway.
 * Failures are non-fatal: the UI simply skips anthem playback.
 * @param {string} [baseUrl]
 * @param {{ timeoutMs?: number }} [options]
 */
export async function fetchHymnManifest(baseUrl = DEFAULT_API_BASE, { timeoutMs = 5000 } = {}) {
  const url = `${String(baseUrl).replace(/\/$/, '')}/api/v1/hymns/manifest`
  const controller = new AbortController()
  const timeout = setTimeout(() => controller.abort(), timeoutMs)
  try {
    const response = await fetch(url, { signal: controller.signal })
    if (!response.ok) {
      throw new Error(`Failed to load hymn manifest: ${response.status}`)
    }
    return response.json()
  } finally {
    clearTimeout(timeout)
  }
}
