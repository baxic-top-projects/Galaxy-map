import { describe, expect, test } from 'vitest'
import { applyFlagManifest, flagForStem, flagUrlForStem } from './flagCatalog.js'

describe('flagCatalog', () => {
  test('resolves flag urls by polity stem case-insensitively', () => {
    applyFlagManifest({
      flags: [
        {
          stem: 'Miradin_Empire',
          url: 'https://cdn.example/state_symbols/miradin_empire_coat_of_arms.png',
          kind: 'coat_of_arms',
        },
      ],
    })
    expect(flagUrlForStem('Miradin_Empire')).toContain('miradin_empire_coat_of_arms.png')
    expect(flagUrlForStem('miradin_empire')).toContain('miradin_empire_coat_of_arms.png')
    expect(flagForStem('MIRADIN_EMPIRE')?.kind).toBe('coat_of_arms')
  })

  test('falls back to public galaxyflags URL when stem is unknown in manifest', () => {
    applyFlagManifest({ flags: [] })
    expect(flagUrlForStem('Efol_Raih')).toBe(
      'https://storage.yandexcloud.net/galaxyflags/state_symbols/efol_raih_coat_of_arms.png?v=transparent1',
    )
  })
})
