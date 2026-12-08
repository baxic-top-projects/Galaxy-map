/** @type {Map<string, { stem: string, url: string, kind: string }>} */
let byStem = new Map()

/** Bumps when the manifest is applied so UI can re-read URLs. */
let revision = 0

/** @type {Set<() => void>} */
const listeners = new Set()

const HYMNS_PUBLIC_BASE = String(
  import.meta.env.VITE_HYMNS_BASE || 'https://storage.yandexcloud.net/galaxyhymns',
).replace(/\/$/, '')

function stemSlug(stem) {
  return String(stem || '')
    .trim()
    .toLowerCase()
    .replace(/[^a-z0-9_]+/g, '_')
    .replace(/^_+|_+$/g, '')
}

function publicHymnUrl(stem) {
  const slug = stemSlug(stem)
  if (!slug || !HYMNS_PUBLIC_BASE) return null
  return `${HYMNS_PUBLIC_BASE}/music/${slug}_hymn.wav`
}

function notify() {
  for (const listener of listeners) listener()
}

/**
 * Subscribe to catalog updates (manifest applied). Returns unsubscribe.
 * @param {() => void} listener
 */
export function subscribeHymnCatalog(listener) {
  listeners.add(listener)
  return () => listeners.delete(listener)
}

export function getHymnCatalogRevision() {
  return revision
}

/**
 * @param {{
 *   hymns?: Array<{ stem?: string, url?: string, kind?: string }>,
 *   publicBaseUrl?: string,
 * } | null | undefined} manifest
 */
export function applyHymnManifest(manifest) {
  byStem = new Map()
  for (const row of manifest?.hymns || []) {
    const stem = String(row.stem || '').trim()
    const url = String(row.url || '').trim()
    if (!stem || !url) continue
    const entry = { stem, url, kind: row.kind || 'hymn' }
    byStem.set(stem, entry)
    byStem.set(stemSlug(stem), entry)
  }
  revision += 1
  notify()
}

/** @param {string | null | undefined} stem */
export function hymnUrlForStem(stem) {
  if (!stem) return null
  return byStem.get(stem)?.url || byStem.get(stemSlug(stem))?.url || publicHymnUrl(stem)
}

/** @param {string | null | undefined} stem */
export function hymnForStem(stem) {
  if (!stem) return null
  const hit = byStem.get(stem) || byStem.get(stemSlug(stem))
  if (hit) return hit
  const url = publicHymnUrl(stem)
  if (!url) return null
  return { stem: String(stem), url, kind: 'hymn' }
}
