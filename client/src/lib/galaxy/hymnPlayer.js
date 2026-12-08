import { hymnUrlForStem } from './hymnCatalog.js'

const MUTE_KEY = 'galaxy-hymn-muted'

/** @type {HTMLAudioElement | null} */
let audio = null
/** @type {string | null} */
let currentStem = null
let muted = loadMuted()

/** @type {Set<() => void>} */
const listeners = new Set()

function loadMuted() {
  try {
    return localStorage.getItem(MUTE_KEY) === '1'
  } catch {
    return false
  }
}

function persistMuted() {
  try {
    localStorage.setItem(MUTE_KEY, muted ? '1' : '0')
  } catch {
    // ignore quota / private mode
  }
}

function notify() {
  for (const listener of listeners) listener()
}

function ensureAudio() {
  if (audio) return audio
  audio = new Audio()
  audio.preload = 'auto'
  audio.loop = false
  return audio
}

export function subscribeHymnPlayer(listener) {
  listeners.add(listener)
  return () => listeners.delete(listener)
}

export function isHymnMuted() {
  return muted
}

export function setHymnMuted(next) {
  muted = !!next
  persistMuted()
  if (muted && audio) {
    audio.pause()
  } else if (!muted && currentStem) {
    playHymnForStem(currentStem)
  }
  notify()
}

export function toggleHymnMuted() {
  setHymnMuted(!muted)
  return muted
}

export function stopHymn() {
  currentStem = null
  if (!audio) return
  audio.pause()
  audio.removeAttribute('src')
  audio.load()
}

/**
 * Play the polity hymn for `stem`. No-ops when muted or URL missing.
 * Re-clicking the same polity restarts from the beginning.
 * @param {string | null | undefined} stem
 */
export function playHymnForStem(stem) {
  const nextStem = stem ? String(stem) : ''
  if (!nextStem) {
    stopHymn()
    return
  }
  currentStem = nextStem
  if (muted) return

  const url = hymnUrlForStem(nextStem)
  if (!url) return

  const el = ensureAudio()
  // Force a fresh load when switching polities or retrying the same stem.
  el.pause()
  if (el.getAttribute('src') !== url) {
    el.setAttribute('src', url)
    el.load()
  }
  const start = () => {
    el.currentTime = 0
    const playPromise = el.play()
    if (playPromise?.catch) {
      playPromise.catch(() => {
        // Autoplay may be blocked until a user gesture; map click already counts.
      })
    }
  }
  if (el.readyState >= 2) start()
  else el.addEventListener('canplay', start, { once: true })
}
