import { describe, expect, it } from 'vitest'

import { closesAt, closesThisMorning, fieldTime, morningAfter, smallHours, stillToCome, timeWords, tomorrowAtEight } from './planned-time'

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

describe('when a night closes: six in London the morning after (AV2, #479)', () => {
  const closes = (at: string) => new Date(morningAfter(Date.parse(at))).toISOString().slice(0, 16)

  it('is the next six in the morning, in winter and in summer', () => {
    expect(closes('2026-12-31T20:00:00Z')).toBe('2027-01-01T06:00')
    expect(closes('2027-01-01T00:30:00Z')).toBe('2027-01-01T06:00')
    expect(closes('2027-01-01T06:00:00Z')).toBe('2027-01-02T06:00')
    // Half past midnight in London, still the day before in UTC.
    expect(closes('2026-07-10T23:30:00Z')).toBe('2026-07-11T05:00')
    expect(closes('2026-07-10T19:00:00Z')).toBe('2026-07-11T05:00')
  })

  it('is six on the new clock the night the clocks change', () => {
    expect(closes('2026-10-24T19:00:00Z')).toBe('2026-10-25T06:00')
    expect(closes('2026-10-25T05:30:00Z')).toBe('2026-10-25T06:00')
    expect(closes('2027-03-27T20:00:00Z')).toBe('2027-03-28T05:00')
  })

  it('is put off by a film settled on later', () => {
    const night = { plannedStart: null, createdAt: '2026-12-19T19:00:00Z', settled: null }
    expect(closesAt(night)).toBe(Date.parse('2026-12-20T06:00:00Z'))
    expect(closesAt({ ...night, settled: { at: '2026-12-20T07:00:00Z' } as never })).toBe(Date.parse('2026-12-21T06:00:00Z'))
  })

  it('is this morning only in the small hours, for a night on now', () => {
    const night = { plannedStart: null, createdAt: '2026-12-20T00:20:00Z', settled: null }
    const at = Date.parse('2026-12-20T00:30:00Z')
    expect([smallHours(at), closesThisMorning(night, at)]).toEqual([true, true])
    expect(closesThisMorning({ ...night, plannedStart: '2026-12-20T20:00:00Z' }, at)).toBe(false)
    expect(smallHours(Date.parse('2026-12-20T06:00:00Z'))).toBe(false)
  })

  it('offers this evening, not tomorrow’s, to somebody planning after midnight', () => {
    const small = new Date(2026, 11, 20, 0, 30).getTime()
    expect(tomorrowAtEight(small)).toBe('2026-12-20T20:00')
    expect(tomorrowAtEight(new Date(2026, 11, 20, 6, 0).getTime())).toBe('2026-12-21T20:00')
  })
})
