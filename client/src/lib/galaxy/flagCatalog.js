/** @type {Map<string, { stem: string, url: string, kind: string }>} */
let byStem = new Map()

/** Bumps when the manifest is applied so UI can re-read URLs. */
let revision = 0

/** @type {Set<() => void>} */
const listeners = new Set()

const FLAGS_PUBLIC_BASE = String(
  import.meta.env.VITE_FLAGS_BASE || 'https://storage.yandexcloud.net/galaxyflags',
).replace(/\/$/, '')

function stemSlug(stem) {
  return String(stem || '')
    .trim()
    .toLowerCase()
    .replace(/[^a-z0-9_]+/g, '_')
    .replace(/^_+|_+$/g, '')
}

function publicFlagUrl(stem) {
  const slug = stemSlug(stem)
  if (!slug || !FLAGS_PUBLIC_BASE) return null
  // Cache-bust after re-uploading transparent coats.
  return `${FLAGS_PUBLIC_BASE}/state_symbols/${slug}_coat_of_arms.png?v=transparent1`
}

function notify() {
  for (const listener of listeners) listener()
}

/**
 * Subscribe to catalog updates (manifest applied). Returns unsubscribe.
 * @param {() => void} listener
 */
export function subscribeFlagCatalog(listener) {
  listeners.add(listener)
  return () => listeners.delete(listener)
}

export function getFlagCatalogRevision() {
  return revision
}

/**
 * @param {{
 *   flags?: Array<{ stem?: string, url?: string, kind?: string }>,
 *   publicBaseUrl?: string,
 * } | null | undefined} manifest
 */
export function applyFlagManifest(manifest) {
  byStem = new Map()
  for (const row of manifest?.flags || []) {
    const stem = String(row.stem || '').trim()
    const url = String(row.url || '').trim()
    if (!stem || !url) continue
    const entry = { stem, url, kind: row.kind || 'coat_of_arms' }
    byStem.set(stem, entry)
    byStem.set(stemSlug(stem), entry)
  }
  revision += 1
  notify()
}

/** @param {string | null | undefined} stem */
export function flagUrlForStem(stem) {
  if (!stem) return null
  return byStem.get(stem)?.url || byStem.get(stemSlug(stem))?.url || publicFlagUrl(stem)
}

/** @param {string | null | undefined} stem */
export function flagForStem(stem) {
  if (!stem) return null
  const hit = byStem.get(stem) || byStem.get(stemSlug(stem))
  if (hit) return hit
  const url = publicFlagUrl(stem)
  if (!url) return null
  return { stem: String(stem), url, kind: 'coat_of_arms' }
}
