import { describe, expect, it } from 'vitest'

import { fieldTime, stillToCome, timeWords, tomorrowAtEight } from './planned-time'

const now = Date.parse('2026-12-20T09:00:00Z')

describe('a night’s time in a field and in words (AL5, #422)', () => {
  it('goes into a field and comes back as the same minute, in summer and in winter', () => {
    for (const at of ['2026-12-26T20:00:00Z', '2027-07-10T19:30:00Z']) {
      expect(new Date(fieldTime(Date.parse(at))).toISOString()).toBe(at.replace('Z', '.000Z'))
    }
  })

  it('begins at eight tomorrow', () => {
    const field = tomorrowAtEight(now)
    expect(field.endsWith('T20:00')).toBe(true)
    expect(Date.parse(field) - now).toBeGreaterThan(0)
    expect(Date.parse(field) - now).toBeLessThan(48 * 3_600_000)
  })

  it('reads as the day and the time, and as nothing while it is half filled in', () => {
    expect(timeWords(fieldTime(Date.parse('2026-12-27T20:00:00Z')), now)).toBe('Sun 27 Dec, 20:00')
    expect(timeWords(fieldTime(Date.parse('2027-01-02T20:00:00Z')), now)).toBe('Sat 2 Jan 2027, 20:00')
    expect(timeWords('', now)).toBeNull()
  })

  it('is one still to come', () => {
    expect(stillToCome(fieldTime(now + 60_000), now)).toBe(true)
    expect(stillToCome(fieldTime(now - 60_000), now)).toBe(false)
    expect(stillToCome('', now)).toBe(false)
  })
})
