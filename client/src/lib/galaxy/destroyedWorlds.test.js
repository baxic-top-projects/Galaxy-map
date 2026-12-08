import { describe, expect, test } from 'vitest'
import {
  annotateDestroyedWorlds,
  destroyedWorldEntry,
  isDestroyedWorld,
} from './destroyedWorlds.js'

describe('destroyedWorlds', () => {
  test('marks open Cold War Void-beam worlds for Koty/Zergs', () => {
    expect(isDestroyedWorld({ token: 'UlnCrown' }, 'Koty')).toBe(true)
    expect(isDestroyedWorld({ token: 'AshKiln' }, 'Zergs')).toBe(true)
    expect(destroyedWorldEntry({ token: 'NarForge' }, 'Koty')?.year).toBe(5625)
  })

  test('does not mark reused tokens under other polities', () => {
    expect(isDestroyedWorld({ token: 'AshKiln' }, 'Miradin_Empire')).toBe(false)
    expect(isDestroyedWorld({ token: 'BorHollow' }, 'Efol_Raih')).toBe(false)
    expect(isDestroyedWorld({ token: 'RavHollow' }, 'Koty')).toBe(false)
  })

  test('annotates system detail worlds', () => {
    const detail = annotateDestroyedWorlds(
      {
        stem: 'Koty',
        worlds: [
          { token: 'UlnCrown', nameEn: 'UlnCrown', nameRu: 'УлнКраун', inhabited: true },
          { token: 'OtherWorld', nameEn: 'OtherWorld', inhabited: true },
        ],
      },
      'Koty',
    )
    expect(detail.worlds[0].destroyed).toBe(true)
    expect(detail.worlds[0].inhabited).toBe(false)
    expect(detail.worlds[1].destroyed).toBe(false)
  })
})
