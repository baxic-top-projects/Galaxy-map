import { describe, expect, test } from 'vitest'
import {
  annotateDestroyedWorlds,
  destroyedWorldEntry,
  isDestroyedWorld,
} from './destroyedWorlds.js'

describe('destroyedWorlds', () => {
  test('marks API-hosted Void-beam worlds on Koty/Zergs systems', () => {
    expect(
      isDestroyedWorld({ id: 'Koty:Radiuth', token: 'IskHaven' }, 'Koty'),
    ).toBe(true)
    expect(
      isDestroyedWorld({ id: 'Zergs:Vesperael', token: 'MirCrown' }, 'Zergs'),
    ).toBe(true)
    expect(destroyedWorldEntry({ id: 'Koty:Caldune', token: 'NarForge' })?.year).toBe(
      5625,
    )
  })

  test('does not mark old lore tokens or wrong hosts', () => {
    expect(isDestroyedWorld({ id: 'Koty:Radiuth', token: 'UlnCrown' }, 'Koty')).toBe(
      false,
    )
    expect(isDestroyedWorld({ id: 'Koty:Noxaros', token: 'IskHaven' }, 'Koty')).toBe(
      false,
    )
    expect(
      isDestroyedWorld({ id: 'Zergs:Daeloth', token: 'AshKiln' }, 'Zergs'),
    ).toBe(false)
    expect(isDestroyedWorld({ token: 'MirCrown' }, 'Miradin_Empire')).toBe(false)
  })

  test('annotates system detail by host token', () => {
    const detail = annotateDestroyedWorlds(
      {
        stem: 'Koty',
        token: 'Radiuth',
        worlds: [
          { token: 'IskHaven', nameEn: 'IskHaven', nameRu: 'ИскХейвен', inhabited: true },
          { token: 'DraWatch', nameEn: 'DraWatch', inhabited: true },
        ],
      },
      'Koty',
    )
    expect(detail.worlds[0].destroyed).toBe(true)
    expect(detail.worlds[0].inhabited).toBe(false)
    expect(detail.worlds[1].destroyed).toBe(false)
  })
})
