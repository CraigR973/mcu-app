import { describe, expect, it } from 'vitest'
import type { MovieNightSession } from '@mcu/shared/movie-night'

import { comingUp, openRow, pastNights, pastRow } from './night-rows'

const now = Date.parse('2026-12-19T20:30:00Z')
const NOT_TOLD = { told: { state: 'notTold', at: null, why: 'noPhone' } }
const person = (id: string, displayName: string, changes: object = {}) => ({ id, displayName, lastSeen: '2026-12-19T19:00:00Z', cantMakeIt: false, told: null, ...changes })
const YOU = person('craig', 'Craig')
const MARK = person('mark', 'Mark')
const SAM = person('sam', 'Sam', { lastSeen: null })
const HEAT = { title: 'Heat', posterPath: '/heat.jpg' }
const night = (changes: object = {}) => ({
  id: 'n', status: 'open', startedById: 'craig', plannedStart: null, createdAt: '2026-12-19T19:00:00Z', endedAt: null, people: [YOU, MARK], match: null, settled: null, watched: null, ...changes,
}) as unknown as MovieNightSession
const SATURDAY = { plannedStart: '2026-12-26T20:00:00Z' }

describe('an open night’s row (AL5, #422)', () => {
  const line = (changes: object, you = 'craig') => { const row = openRow(night(changes), you, now); return [row.title, row.line] }

  it('says when, who with, and that no film is chosen', () => {
    expect(line({})).toEqual(['Tonight with Mark', 'No film chosen yet'])
    expect(line(SATURDAY)).toEqual(['Sat 26 Dec with Mark', '20:00 · No film chosen yet'])
  })

  it('is who wants a film until you have opened it, and says when you can’t make it', () => {
    const asked = { people: [YOU, { ...MARK, lastSeen: null }, SAM] }
    expect(line(asked, 'mark')).toEqual(['Craig wants a film for tonight', 'No film chosen yet'])
    expect(line({ ...SATURDAY, ...asked }, 'mark')).toEqual(['Craig wants a film for Sat 26 Dec', '20:00 · No film chosen yet'])
    expect(line({ people: [YOU, { ...MARK, lastSeen: null, cantMakeIt: true }] }, 'mark')).toEqual(['Tonight with Craig', 'You said you can’t make it'])
  })

  it('is the film once one is settled on', () => {
    const settled = { settled: { film: HEAT }, match: HEAT }
    expect(openRow(night({ ...settled, ...SATURDAY }), 'craig', now)).toMatchObject({ title: 'Heat', line: 'Sat 26 Dec, 20:00 · with Mark', film: HEAT })
    expect(line(settled)).toEqual(['Heat', 'Tonight · with Mark'])
    expect(line({ ...settled, people: [YOU, { ...MARK, cantMakeIt: true }] }, 'mark')[1]).toBe('Tonight · you can’t make it')
  })

  it('names anybody who has not been told, unless they can’t make it', () => {
    const warning = (people: object[]) => openRow(night({ people }), 'craig', now).warning
    expect(warning([YOU, MARK])).toBeNull()
    expect(warning([YOU, MARK, { ...SAM, ...NOT_TOLD }])).toBe('Sam not told yet')
    expect(warning([YOU, { ...MARK, ...NOT_TOLD }, { ...SAM, ...NOT_TOLD }])).toBe('Mark and Sam not told yet')
    expect(warning([YOU, MARK, { ...SAM, ...NOT_TOLD, cantMakeIt: true }])).toBeNull()
  })
})

describe('a past night’s row (AL5, #422)', () => {
  const OVER = { status: 'ended', createdAt: '2026-10-11T19:00:00Z', endedAt: '2026-10-11T23:00:00Z', match: HEAT }
  const row = (changes: object, you = 'craig') => pastRow(night({ ...OVER, ...changes }), you, now)

  it('is the film, the day and who was in', () => {
    expect(row({})).toMatchObject({ film: HEAT, title: 'Heat', line: '11 Oct, with Mark' })
    expect(row({ people: [YOU, MARK, { ...SAM, cantMakeIt: true }] }).line).toBe('11 Oct, with Mark')
    expect(row({ people: [YOU, { ...SAM, cantMakeIt: true }] }).line).toBe('11 Oct, just you')
    expect(row({ people: [YOU, MARK, SAM] }, 'sam').line).toBe('11 Oct, with Craig and Mark')
    expect(row({ people: [YOU, MARK, { ...SAM, cantMakeIt: true }] }, 'sam').line).toBe('11 Oct · without you')
    expect(row({ createdAt: '2025-10-11T19:00:00Z' }).line).toBe('11 Oct 2025, with Mark')
  })

  it('says a night was called off', () => {
    expect(row({ ...SATURDAY, endedAt: '2026-12-19T10:00:00Z' }).line).toBe('26 Dec, with Mark · called off')
  })

  it('is apart from the ones that came to no film', () => {
    const none = { ...OVER, id: 'none', match: null }
    const { withFilm, without } = pastNights([night(none), night(OVER), night()], now)
    expect([withFilm.map((one) => one.id), without.map((one) => one.id)]).toEqual([['n'], ['none']])
    expect(pastRow(without[0], 'craig', now)).toMatchObject({ film: null, title: 'Sun 11 Oct with Mark', line: 'No film settled on' })
    expect(pastRow(night({ ...none, ...SATURDAY }), 'craig', now).line).toBe('Called off')
  })
})

describe('when a night is past (AV2, #479)', () => {
  const ids = (list: MovieNightSession[]) => list.map((one) => one.id)
  const planned = night({ plannedStart: '2026-12-19T20:00:00Z' })
  const at = (time: string) => {
    const when = Date.parse(time)
    return { coming: ids(comingUp([planned], when)), past: ids(pastNights([planned], when).without) }
  }

  it('is still on at half past midnight, and gone at six in the morning', () => {
    expect(at('2026-12-19T23:59:00Z')).toEqual({ coming: ['n'], past: [] })
    expect(at('2026-12-20T00:30:00Z')).toEqual({ coming: ['n'], past: [] })
    expect(at('2026-12-20T05:59:00Z')).toEqual({ coming: ['n'], past: [] })
    expect(at('2026-12-20T06:00:00Z')).toEqual({ coming: [], past: ['n'] })
  })

  it('is past once it has ended, whatever the time', () => {
    const over = night({ status: 'ended', endedAt: '2026-12-19T20:10:00Z' })
    expect(ids(comingUp([over], now))).toEqual([])
  })
})
