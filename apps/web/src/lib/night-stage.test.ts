import { describe, expect, it } from 'vitest'
import type { MovieNightSession } from '@mcu/shared/movie-night'

import {
  askedFor, endWords, filmHeading, hasStarted, inLine, nightStage, settledLine, wasCalledOff, whenWords, type NightStage,
} from './night-stage'

const now = Date.parse('2026-12-19T20:00:00Z')
const person = (id: string, displayName: string, changes: object = {}) => ({
  id, displayName, invited: id !== 'craig', lastSeen: '2026-12-19T19:58:00Z', told: null, cantMakeIt: false, ...changes,
})
const YOU = person('craig', 'Craig')
const MARK = person('mark', 'Mark')
/** Asked, and has not opened it. */
const SAM = person('sam', 'Sam', { lastSeen: null })
const OUT = { cantMakeIt: true }
const film = (title: string) => ({ suggestionId: title, movieId: title, title, year: 1995, posterPath: null, runtimeMinutes: 170, places: [], loggedAt: null })
const night = (changes: object = {}) => ({
  id: 'n', status: 'open', startedById: 'craig', plannedStart: null, createdAt: '2026-12-19T19:00:00Z', endedAt: null, people: [YOU, MARK, SAM],
  match: null, settled: null, ...changes,
}) as unknown as MovieNightSession

describe('nightStage — which screen a night is (AL4, #422; AT2, #474)', () => {
  const stage = (changes: object, you = 'craig'): NightStage => nightStage(night(changes), you)
  const settled = { settled: { film: film('Heat'), at: '2026-12-19T20:00:00Z', by: null } }

  it('is choosing until a film is chosen, and over once it has ended', () => {
    expect(stage({})).toBe('choosing')
    expect(stage(settled)).toBe('settled')
    expect(stage({ ...settled, status: 'ended' })).toBe('over')
  })

  it('is each person’s own when one can’t make it, though a chosen film is for everybody', () => {
    const people = [YOU, MARK, { ...SAM, ...OUT }]
    expect(stage({ people }, 'sam')).toBe('out')
    expect(stage({ people }, 'mark')).toBe('choosing')
    expect(stage({ people, ...settled }, 'sam')).toBe('settled')
  })
})

describe('what somebody who was asked reads (AL4, #422)', () => {
  it('is who wants a film, and for when', () => {
    expect(askedFor(night(), 'mark', now)).toBe('Craig wants a film for tonight')
    expect(askedFor(night({ plannedStart: '2026-12-26T20:30:00Z' }), 'mark', now)).toBe('Craig wants a film for Sat 26 Dec')
  })

  it('is not said to whoever started it, or for somebody who can’t make it, or of a night that does not say', () => {
    expect(askedFor(night(), 'craig', now)).toBeNull()
    expect(askedFor(night({ people: [{ ...YOU, ...OUT }, MARK] }), 'mark', now)).toBeNull()
    expect(askedFor(night({ startedById: undefined }), 'mark', now)).toBeNull()
  })

  it('has the day wherever the evening is named', () => {
    const planned = night({ plannedStart: '2026-12-26T20:30:00Z' })
    expect([whenWords(night(), now), whenWords(planned, now)]).toEqual(['tonight', 'on Sat 26 Dec'])
    expect([filmHeading(night(), now), filmHeading(planned, now)]).toEqual(['Tonight’s film', 'Film for Sat 26 Dec'])
  })
})

describe('who’s in, once the film is settled (AL4, #422)', () => {
  const told = (state: string, changes: object = {}) => ({ told: { state, at: null, why: null, ...changes } })
  const line = (changes: object, you = 'craig') => inLine({ ...MARK, ...changes } as never, you, now)

  it('is in, can’t make it, or has not heard', () => {
    expect(line({})).toEqual({ words: 'In', tone: 'in' })
    expect(line(told('told', { at: '2026-12-19T19:59:00Z' }))).toEqual({ words: 'In', tone: 'in' })
    expect(line({ ...OUT, ...told('notTold', { why: 'noPhone' }) })).toEqual({ words: 'Can’t make it', tone: 'quiet' })
    expect(line(told('notTold', { why: 'noPhone' }))).toEqual({ words: 'Not told yet', tone: 'warn' })
    expect(line({ lastSeen: null })).toEqual({ words: 'Not opened yet', tone: 'quiet' })
    expect(line({ lastSeen: null, ...told('told', { at: '2026-12-19T19:14:00Z' }) })).toEqual({ words: 'Told 19:14', tone: 'quiet' })
  })

  it('says whose choice it was and who knows', () => {
    const settled = (by: string | null, people: object[]) => night({ people, settled: { film: film('Heat'), at: '2026-12-19T20:00:00Z', by: by ? { id: by, displayName: by === 'mark' ? 'Mark' : 'Craig' } : null } })
    const knows = { ...MARK, ...told('told', { at: '2026-12-19T20:00:00Z' }) }
    expect(settledLine(settled('craig', [YOU, knows, SAM]), 'craig')).toBe('Mark has been told.')
    expect(settledLine(settled('craig', [YOU, knows]), 'mark')).toBe('Craig settled on it.')
    expect(settledLine(settled('mark', [YOU, MARK, { ...SAM, ...told('told') }]), 'craig')).toBe('Mark settled on it. Sam has been told.')
    // Nobody is said to know who does not.
    expect(settledLine(settled('craig', [YOU, { ...MARK, ...told('held') }]), 'craig')).toBe('')
  })
})

describe('ending a night (AL5, #422)', () => {
  const later = { plannedStart: '2026-12-26T20:00:00Z' }
  const settled = { settled: { film: film('Heat'), at: '2026-12-19T20:00:00Z', by: null } }

  it('says who is told when one still to come is called off', () => {
    expect(endWords(night(later), 'craig', now)).toBe('Mark and Sam are told it’s off.')
    expect(endWords(night({ ...later, people: [YOU, MARK, { ...SAM, ...OUT }] }), 'craig', now)).toBe('Mark is told it’s off.')
    expect(endWords(night({ ...later, people: [YOU] }), 'craig', now)).toBe('It’s taken off what’s coming up.')
  })

  it('says what is kept of one that is under way', () => {
    expect(endWords(night(), 'craig', now)).toBe('It’s kept under Past nights with no film. The list stays as it is.')
    expect(endWords(night({ ...settled, plannedStart: '2026-12-19T19:30:00Z' }), 'craig', now)).toBe('It’s taken off what’s coming up. Heat is kept under Past nights.')
    expect([hasStarted(night(), now), hasStarted(night(later), now)]).toEqual([true, false])
  })

  it('was called off only if it ended before its time', () => {
    expect(wasCalledOff(night({ ...later, endedAt: '2026-12-20T10:00:00Z' }))).toBe(true)
    expect(wasCalledOff(night({ ...later, endedAt: '2026-12-26T23:00:00Z' }))).toBe(false)
    expect(wasCalledOff(night({ endedAt: '2026-12-20T10:00:00Z' }))).toBe(false)
    expect(wasCalledOff(night(later))).toBe(false)
  })
})
