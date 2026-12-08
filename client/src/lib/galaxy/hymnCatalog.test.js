import { describe, expect, test } from 'vitest'
import { applyHymnManifest, hymnForStem, hymnUrlForStem } from './hymnCatalog.js'

describe('hymnCatalog', () => {
  test('resolves hymn urls by polity stem case-insensitively', () => {
    applyHymnManifest({
      hymns: [
        {
          stem: 'Miradin_Empire',
          url: 'https://cdn.example/music/miradin_empire_hymn.wav',
          kind: 'hymn',
        },
      ],
    })
    expect(hymnUrlForStem('Miradin_Empire')).toContain('miradin_empire_hymn.wav')
    expect(hymnUrlForStem('miradin_empire')).toContain('miradin_empire_hymn.wav')
    expect(hymnForStem('MIRADIN_EMPIRE')?.kind).toBe('hymn')
  })

  test('falls back to public galaxyhymns URL when stem is unknown in manifest', () => {
    applyHymnManifest({ hymns: [] })
    expect(hymnUrlForStem('Efol_Raih')).toBe(
      'https://storage.yandexcloud.net/galaxyhymns/music/efol_raih_hymn.wav',
    )
  })
})
