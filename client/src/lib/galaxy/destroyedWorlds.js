/**
 * Worlds erased by Miradin Planet-Killer Battery (Void → portal beam).
 * Tokens are the inhabited worlds that exist on live API systems with
 * stem Koty/Zergs (map id `Polity:systemToken`).
 */

/** @typedef {{ token: string, stem: string, systemToken: string, year: number, nameEn: string, nameRu: string, cause?: string }} DestroyedWorld */

/** @type {DestroyedWorld[]} */
export const VOID_BEAM_DESTROYED_WORLDS = [
  {
    token: 'IskHaven',
    stem: 'Koty',
    systemToken: 'Radiuth',
    year: 5500,
    nameEn: 'IskHaven',
    nameRu: 'ИскХейвен',
    cause: 'void_beam',
  },
  {
    token: 'HalHollow',
    stem: 'Koty',
    systemToken: 'Umbess',
    year: 5560,
    nameEn: 'HalHollow',
    nameRu: 'ХалХоллоу',
    cause: 'void_beam',
  },
  {
    token: 'NarForge',
    stem: 'Koty',
    systemToken: 'Caldune',
    year: 5625,
    nameEn: 'NarForge',
    nameRu: 'НарФордж',
    cause: 'void_beam',
  },
  {
    token: 'YorDelta',
    stem: 'Koty',
    systemToken: 'Saphune',
    year: 5680,
    nameEn: 'YorDelta',
    nameRu: 'ЙорДельта',
    cause: 'void_beam',
  },
  {
    token: 'ArWatch',
    stem: 'Zergs',
    systemToken: 'Vesperiel',
    year: 5700,
    nameEn: 'ArWatch',
    nameRu: 'АрВотч',
    cause: 'void_beam',
  },
  {
    token: 'LorForge',
    stem: 'Zergs',
    systemToken: 'Xelium',
    year: 5800,
    nameEn: 'LorForge',
    nameRu: 'ЛорФордж',
    cause: 'void_beam',
  },
  {
    token: 'MirCrown',
    stem: 'Zergs',
    systemToken: 'Vesperael',
    year: 5875,
    nameEn: 'MirCrown',
    nameRu: 'МирКраун',
    cause: 'void_beam',
  },
  {
    token: 'TorForge',
    stem: 'Koty',
    systemToken: 'Daelyx',
    year: 5920,
    nameEn: 'TorForge',
    nameRu: 'ТорФордж',
    cause: 'void_beam',
  },
  {
    token: 'XanRidge',
    stem: 'Koty',
    systemToken: 'Tyror',
    year: 5955,
    nameEn: 'XanRidge',
    nameRu: 'КсанРидж',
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

function stemsForWorld(world, fallbackStem = null) {
  const stems = []
  const push = (value) => {
    const next = norm(value)
    if (next && !stems.includes(next)) stems.push(next)
  }
  const id = String(world?.id || '')
  if (id.includes(':')) push(id.split(':', 1)[0])
  push(world?.canonStem)
  push(world?.systemStem)
  push(world?.stem)
  push(fallbackStem)
  return stems
}

function systemTokenForWorld(world, fallbackSystemToken = null) {
  const id = String(world?.id || world?.systemId || '')
  if (id.includes(':')) {
    const tok = id.split(':').slice(1).join(':')
    if (tok) return norm(tok)
  }
  const direct = world?.systemToken || world?.hostToken || world?.starToken
  if (direct) return norm(direct)
  if (fallbackSystemToken) return norm(fallbackSystemToken)
  return ''
}

function systemTokenMatches(rowToken, worldToken) {
  const row = norm(rowToken)
  const world = norm(worldToken)
  if (!row || !world) return false
  if (world === row) return true
  return world.startsWith(row)
}

/**
 * @param {{ token?: string, nameEn?: string, stem?: string, role?: string, id?: string } | null | undefined} world
 * @param {string | null | undefined} [fallbackStem]
 * @param {string | null | undefined} [fallbackSystemToken]
 */
export function destroyedWorldEntry(world, fallbackStem = null, fallbackSystemToken = null) {
  if (!world) return null
  const token = norm(world.token || world.nameEn)
  if (!token) return null
  const stems = stemsForWorld(world, fallbackStem)
  const sysTok = systemTokenForWorld(world, fallbackSystemToken)
  const role = String(world.role || '').toLowerCase()

  const hit = VOID_BEAM_DESTROYED_WORLDS.find((row) => {
    if (norm(row.token) !== token) return false
    if (stems.length && !stems.includes(norm(row.stem))) return false
    if (sysTok) return systemTokenMatches(row.systemToken, sysTok)
    if (fallbackSystemToken) return systemTokenMatches(row.systemToken, fallbackSystemToken)
    return false
  })
  if (hit) return hit

  if (
    role.includes('destroyed') &&
    (sysTok || fallbackSystemToken || stems.includes('koty') || stems.includes('zergs'))
  ) {
    return {
      token: world.token || world.nameEn || '',
      stem: stems[0] || world.stem || fallbackStem || '',
      systemToken: sysTok || fallbackSystemToken || '',
      year: 0,
      nameEn: world.nameEn || world.token || '',
      nameRu: world.nameRu || world.nameEn || world.token || '',
      cause: 'destroyed',
    }
  }
  return null
}

export function isDestroyedWorld(world, fallbackStem = null, fallbackSystemToken = null) {
  return Boolean(destroyedWorldEntry(world, fallbackStem, fallbackSystemToken))
}

export function annotateDestroyedWorlds(detail, systemStem = null) {
  if (!detail || typeof detail !== 'object') return detail
  const stem = systemStem || detail.stem || null
  const systemToken = detail.token || null
  const mark = (world) => {
    if (!world || typeof world !== 'object') return world
    const entry = destroyedWorldEntry(world, stem, systemToken)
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
