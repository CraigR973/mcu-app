import { describe, expect, it } from 'vitest'
import type { EraseLine } from '@mcu/shared/people'

import { erasedSummary, lineText, sameName } from './erase'

const line = (count: number, others: number, overrides: Partial<EraseLine> = {}): EraseLine => ({
  table: 'cinema_trip_invitees',
  effect: 'deleted',
  count,
  others,
  label: count === 1 ? 'cinema trip invitation' : 'cinema trip invitations',
  ...overrides,
})

describe('the words around Remove and erase — AS6 (PV59-03)', () => {
  it('counts a line, and says how much of it is other people’s', () => {
    expect(lineText(line(2, 0))).toBe('2 cinema trip invitations')
    expect(lineText(line(3, 2))).toBe('3 cinema trip invitations (2 of them other people’s)')
    expect(lineText(line(1, 1))).toBe('1 cinema trip invitation (someone else’s)')
    expect(lineText(line(2, 2))).toBe('2 cinema trip invitations (all other people’s)')
    expect(lineText(line(1234, 0, { table: 'watch_log', label: 'watches' }))).toBe(`${(1234).toLocaleString()} watches`)
    expect(lineText(line(1, 0, { table: 'profiles', label: 'their account' }))).toBe('their account')
  })

  it('compares a typed name as sign-in does, and never matches nothing', () => {
    expect(sameName('  pat  ', 'Pat')).toBe(true)
    expect(sameName('mary  jo', 'Mary Jo')).toBe(true)
    expect(sameName('pa', 'Pat')).toBe(false)
    expect(sameName('   ', '')).toBe(false)
  })

  it('sums what went and what moved, and names no table', () => {
    const lines = [
      line(1, 0, { table: 'profiles', label: 'their account' }),
      line(4, 1),
      line(2, 0, { table: 'assigned_reviews', effect: 'reassigned', label: 'collection questions' }),
      line(3, 0, { table: 'collection_items', effect: 'unlinked', label: 'copies they added' }),
    ]
    expect(erasedSummary('Pat', { personId: crypto.randomUUID(), access: 'member', lines, total: 10 })).toBe(
      'Pat was erased: 5 rows deleted, 2 moved to you.',
    )
    expect(erasedSummary('Pat', { personId: crypto.randomUUID(), access: 'member', lines: lines.slice(0, 2), total: 5 })).toBe(
      'Pat was erased: 5 rows deleted.',
    )
  })
})
