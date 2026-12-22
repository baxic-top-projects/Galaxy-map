const SITE_ORIGIN = 'https://galaxy.baxic.ru'

export function localeFromPath(pathname = '/') {
  const path = pathname.replace(/\/+$/, '') || '/'
  if (path === '/en' || path.startsWith('/en/')) return 'en'
  return 'ru'
}

export function stripLocalePrefix(pathname = '/') {
  const path = pathname.replace(/\/+$/, '') || '/'
  if (path === '/en') return '/'
  if (path.startsWith('/en/')) return path.slice(3) || '/'
  return path
}

export function withLocalePrefix(locale, path = '/') {
  const clean = stripLocalePrefix((path || '/').split('?')[0])
  if (locale !== 'en') return clean
  if (clean === '/') return '/en'
  return `/en${clean.startsWith('/') ? clean : `/${clean}`}`
}

export function localizedPath(locale, path = '/') {
  const queryIndex = path.indexOf('?')
  const pathname = queryIndex === -1 ? path : path.slice(0, queryIndex)
  const search = queryIndex === -1 ? '' : path.slice(queryIndex)
  return `${withLocalePrefix(locale, pathname)}${search}`
}

export function localeHomePath(locale) {
  return locale === 'en' ? `${SITE_ORIGIN}/en` : `${SITE_ORIGIN}/`
}
