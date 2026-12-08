/**
 * Worlds erased by Miradin Planet-Killer Battery (Void → portal beam).
 * Tokens like AshKiln / BorHollow / RavHollow are reused across polities —
 * match by polity stem when listed.
 */

/** @typedef {{ token: string, stem: string, year: number, nameEn: string, nameRu: string, cause?: string }} DestroyedWorld */

/** @type {DestroyedWorld[]} */
export const VOID_BEAM_DESTROYED_WORLDS = [
  // Open Cold War narrative (STORIES)
  {
    token: 'UlnCrown',
    stem: 'Koty',
    year: 5500,
    nameEn: 'UlnCrown',
    nameRu: 'УлнКраун',
    cause: 'void_beam',
  },
  {
    token: 'HalHollow',
    stem: 'Koty',
    year: 5560,
    nameEn: 'HalHollow',
    nameRu: 'ХалХоллоу',
    cause: 'void_beam',
  },
  {
    token: 'NarForge',
    stem: 'Koty',
    year: 5625,
    nameEn: 'NarForge',
    nameRu: 'НарФордж',
    cause: 'void_beam',
  },
  {
    token: 'AshKiln',
    stem: 'Zergs',
    year: 5875,
    nameEn: 'AshKiln',
    nameRu: 'АшКилм',
    cause: 'void_beam',
  },
  {
    token: 'TorForge',
    stem: 'Koty',
    year: 5920,
    nameEn: 'TorForge',
    nameRu: 'ТорФордж',
    cause: 'void_beam',
  },
  // Classified Cold War shelf (STATES / VoidFortress)
  {
    token: 'DorHollow',
    stem: 'Koty',
    year: 5680,
    nameEn: 'DorHollow',
    nameRu: 'ДорХоллоу',
    cause: 'void_beam',
  },
  {
    token: 'BorHollow',
    stem: 'Zergs',
    year: 5700,
    nameEn: 'BorHollow',
    nameRu: 'БорХоллоу',
    cause: 'void_beam',
  },
  {
    token: 'RavHollow',
    stem: 'Zergs',
    year: 5800,
    nameEn: 'RavHollow',
    nameRu: 'РавХоллоу',
    cause: 'void_beam',
  },
  {
    token: 'WyrRidge',
    stem: 'Koty',
    year: 5955,
    nameEn: 'WyrRidge',
    nameRu: 'ВирРидж',
    cause: 'void_beam',
  },
  {
    token: 'ZergVarWatch',
    stem: 'Zergs',
    year: 5700,
    nameEn: 'ZergVarWatch',
    nameRu: 'ZergВарВотч',
    cause: 'void_beam',
  },
  {
    token: 'ZergArKiln',
    stem: 'Zergs',
    year: 5800,
    nameEn: 'ZergArKiln',
    nameRu: 'ZergАрКилм',
    cause: 'void_beam',
  },
]

function norm(value) {
  return String(value || '')
    .trim()
    .toLowerCase()
    .replace(/[^a-z0-9_]+/g, '_')
    .replace(/^_+|_+$/g, '')
}

/**
 * @param {{ token?: string, nameEn?: string, stem?: string, systemStem?: string, role?: string } | null | undefined} world
 * @param {string | null | undefined} [fallbackStem]
 */
export function destroyedWorldEntry(world, fallbackStem = null) {
  if (!world) return null
  const token = norm(world.token || world.nameEn)
  if (!token) return null
  const stem = norm(world.stem || world.systemStem || fallbackStem)
  const role = String(world.role || '').toLowerCase()

  const hit = VOID_BEAM_DESTROYED_WORLDS.find((row) => {
    if (norm(row.token) !== token) return false
    if (!stem) return true
    return norm(row.stem) === stem
  })
  if (hit) return hit

  // Fallback: STATES role already says destroyed (any polity).
  if (role.includes('destroyed')) {
    return {
      token: world.token || world.nameEn || '',
      stem: world.stem || fallbackStem || '',
      year: 0,
      nameEn: world.nameEn || world.token || '',
      nameRu: world.nameRu || world.nameEn || world.token || '',
      cause: 'destroyed',
    }
  }
  return null
}

/**
 * @param {{ token?: string, nameEn?: string, stem?: string, role?: string } | null | undefined} world
 * @param {string | null | undefined} [fallbackStem]
 */
export function isDestroyedWorld(world, fallbackStem = null) {
  return Boolean(destroyedWorldEntry(world, fallbackStem))
}

/**
 * Annotate system detail worlds with destroyed metadata for the HUD.
 * @param {any} detail
 * @param {string | null | undefined} systemStem
 */
export function annotateDestroyedWorlds(detail, systemStem = null) {
  if (!detail || typeof detail !== 'object') return detail
  const stem = systemStem || detail.stem || null
  const mark = (world) => {
    if (!world || typeof world !== 'object') return world
    const entry = destroyedWorldEntry(world, stem)
    if (!entry) return { ...world, destroyed: false }
    return {
      ...world,
      destroyed: true,
      destroyedYear: entry.year || world.destroyedYear || null,
      destroyedCause: entry.cause || 'void_beam',
      inhabited: false,
    }
  }
  return {
    ...detail,
    worlds: Array.isArray(detail.worlds) ? detail.worlds.map(mark) : detail.worlds,
    uninhabited: Array.isArray(detail.uninhabited)
      ? detail.uninhabited.map(mark)
      : detail.uninhabited,
  }
}
