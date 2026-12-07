/** @type {Map<string, { stem: string, url: string, kind: string }>} */
let byStem = new Map()

function stemSlug(stem) {
  return String(stem || '')
    .trim()
    .toLowerCase()
    .replace(/[^a-z0-9_]+/g, '_')
    .replace(/^_+|_+$/g, '')
}

/**
 * @param {{
 *   flags?: Array<{ stem?: string, url?: string, kind?: string }>,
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
}

/** @param {string | null | undefined} stem */
export function flagUrlForStem(stem) {
  if (!stem) return null
  return byStem.get(stem)?.url || byStem.get(stemSlug(stem))?.url || null
}

/** @param {string | null | undefined} stem */
export function flagForStem(stem) {
  if (!stem) return null
  return byStem.get(stem) || byStem.get(stemSlug(stem)) || null
}
