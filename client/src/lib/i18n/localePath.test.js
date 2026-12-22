import { describe, expect, test } from 'vitest'
import {
  localeFromPath,
  localizedPath,
  stripLocalePrefix,
  withLocalePrefix,
} from './localePath.js'

describe('localePath', () => {
  test('detects russian and english urls', () => {
    expect(localeFromPath('/')).toBe('ru')
    expect(localeFromPath('/login')).toBe('ru')
    expect(localeFromPath('/en')).toBe('en')
    expect(localeFromPath('/en/')).toBe('en')
    expect(localeFromPath('/en/login')).toBe('en')
  })

  test('strips the english prefix before routing', () => {
    expect(stripLocalePrefix('/en')).toBe('/')
    expect(stripLocalePrefix('/en/login')).toBe('/login')
    expect(stripLocalePrefix('/admin/roles')).toBe('/admin/roles')
  })

  test('keeps query strings when switching language urls', () => {
    expect(withLocalePrefix('en', '/')).toBe('/en')
    expect(withLocalePrefix('en', '/login')).toBe('/en/login')
    expect(localizedPath('en', '/verify-email?email=a%40b.c')).toBe(
      '/en/verify-email?email=a%40b.c',
    )
    expect(localizedPath('ru', '/en/login')).toBe('/login')
  })
})
