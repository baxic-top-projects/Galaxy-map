import { mkdirSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { describe, expect, test } from 'vitest'
import { resolveDistFile } from '../../../scripts/serve-dist.mjs'

describe('serve-dist locale files', () => {
  test('serves english html for /en and russian html for /', () => {
    const root = join(tmpdir(), `galaxy-dist-${Date.now()}`)
    mkdirSync(join(root, 'en'), { recursive: true })
    writeFileSync(join(root, 'index.html'), 'ru')
    writeFileSync(join(root, 'en', 'index.html'), 'en')

    expect(resolveDistFile('/', root).endsWith('index.html')).toBe(true)
    expect(resolveDistFile('/en', root).replaceAll('\\', '/')).toMatch(/\/en\/index\.html$/)
    expect(resolveDistFile('/en/login', root).replaceAll('\\', '/')).toMatch(/\/en\/index\.html$/)
    expect(resolveDistFile('/login', root).endsWith('index.html')).toBe(true)
  })
})
