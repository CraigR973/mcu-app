import { describe, expect, it } from 'vitest'
import type { NightInProgress, NightInvite } from '@mcu/shared'
import type { MovieNightSession } from '@mcu/shared/movie-night'

import { inviteWords, nightTitle, progressWords, turnedDownWords, upvotedBy, yearAndRuntime } from './night-words'

const CRAIG = '11111111-1111-4111-8111-111111111111'
const person = (id: string, displayName: string, changes = {}) => ({ id, displayName, invited: false, lastSeen: null, told: null, cantMakeIt: false, ...changes })
const YOU = person(CRAIG, 'Craig')
const MARK = person('mark', 'Mark')
const SAM = person('sam', 'Sam')
const night = (changes: Partial<MovieNightSession> = {}) => ({
  id: 'n', status: 'open', filters: {}, plannedStart: null, createdAt: '2026-12-19T19:00:00Z', endedAt: null, people: [YOU, MARK], ...changes,
}) as unknown as MovieNightSession
const now = Date.parse('2026-12-19T20:00:00Z')

describe('nightTitle', () => {
  it('names the evening and who else is in', () => {
    expect(nightTitle(night(), CRAIG, now)).toBe('Tonight with Mark')
    expect(nightTitle(night({ people: [YOU, MARK, SAM] }), CRAIG, now)).toBe('Tonight with Mark and Sam')
    expect(nightTitle(night({ people: [YOU] }), CRAIG, now)).toBe('Tonight, just you so far')
    // To Mark it is a night with Craig.
    expect(nightTitle(night(), 'mark', now)).toBe('Tonight with Craig')
  })

  it('leaves out somebody who can’t make it (AL4, #422)', () => {
    expect(nightTitle(night({ people: [YOU, MARK, { ...SAM, cantMakeIt: true }] }), CRAIG, now)).toBe('Tonight with Mark')
    expect(nightTitle(night({ people: [YOU, { ...MARK, cantMakeIt: true }] }), CRAIG, now)).toBe('Tonight, just you so far')
  })

  it('is still tonight past midnight, and has its date once the evening has gone', () => {
    expect(nightTitle(night(), CRAIG, Date.parse('2026-12-20T01:30:00Z'))).toBe('Tonight with Mark')
    expect(nightTitle(night(), CRAIG, Date.parse('2026-12-20T18:00:00Z'))).toBe('Sat 19 Dec with Mark')
  })

  it('has the date of a planned night until the day comes, in UK time', () => {
    const planned = night({ plannedStart: '2026-12-26T20:30:00Z' })
    expect(nightTitle(planned, CRAIG, now)).toBe('Sat 26 Dec with Mark')
    expect(nightTitle(planned, CRAIG, Date.parse('2026-12-26T09:00:00Z'))).toBe('Tonight with Mark')
    // Half past midnight on the 2nd, UK summer time, is still the 1st in UTC.
    expect(nightTitle(night({ plannedStart: '2027-07-01T23:30:00Z' }), CRAIG, now)).toBe('Fri 2 Jul 2027 with Mark')
  })
})

describe('a night on Home (AL3, #422)', () => {
  const invite = (changes: Partial<NightInvite> = {}): NightInvite => ({
    sessionId: 'n', fromName: 'Craig', withNames: ['Sam'], films: 13, posters: [], plannedStart: null, createdAt: '2026-12-19T19:00:00Z', settledOn: null, ...changes,
  })
  const going = (changes: Partial<NightInProgress> = {}): NightInProgress => ({
    sessionId: 'n', withNames: ['Mark'], films: 13, state: 'choosing', matchTitle: null, plannedStart: null, createdAt: '2026-12-19T19:00:00Z', others: 0, ...changes,
  })

  it('says who asked, when, who else and how many films', () => {
    expect(inviteWords(invite(), now)).toEqual({ title: 'Craig asked you to a movie night', detail: 'Tonight, with Sam. 13 films on the list.' })
    expect(inviteWords(invite({ withNames: [], films: 1 }), now).detail).toBe('Tonight. 1 film on the list.')
    expect(inviteWords(invite({ withNames: ['Sam', 'Robin'], films: 0 }), now).detail).toBe('Tonight, with Sam and Robin.')
    // A planned night has its day and its time, in UK time.
    expect(inviteWords(invite({ plannedStart: '2026-12-26T20:00:00Z' }), now).detail).toBe('Sat 26 Dec at 20:00, with Sam. 13 films on the list.')
    expect(inviteWords(invite({ plannedStart: '2026-12-19T21:00:00Z' }), now).detail).toBe('Tonight at 21:00, with Sam. 13 films on the list.')
  })

  it('says the film once one is settled on, and who can see you can’t make it (AL4)', () => {
    expect(inviteWords(invite({ settledOn: 'Heat' }), now).detail).toBe('Tonight, with Sam. The film is Heat.')
    expect(turnedDownWords(invite(), now)).toBe('Craig can see you can’t make it tonight.')
    expect(turnedDownWords(invite({ plannedStart: '2026-12-26T20:00:00Z' }), now)).toBe('Craig can see you can’t make it on Sat 26 Dec.')
  })

  it('says the film, or how many are on the list to choose from (AT2, #474)', () => {
    expect(progressWords(going({ state: 'settled', matchTitle: 'Heat' }), now).detail).toBe('The film is Heat')
    expect(progressWords(going(), now)).toEqual({ title: 'Tonight with Mark', detail: '13 films on the list' })
    expect(progressWords(going({ withNames: [], films: 0 }), now)).toEqual({ title: 'Tonight, just you so far', detail: 'Nothing on the list yet' })
  })
})

it('names who upvoted a film, the reader as themselves', () => {
  expect(upvotedBy({ upvotes: [YOU, MARK, SAM], mine: true })).toBe('Upvoted by you, Mark and Sam')
  expect(upvotedBy({ upvotes: [MARK], mine: false })).toBe('Upvoted by Mark')
  expect(upvotedBy({ upvotes: [], mine: false })).toBe('')
})

it('writes a year and a running time, or whichever is known', () => {
  expect(yearAndRuntime({ year: 1973, runtimeMinutes: 122 })).toBe('1973 · 2h 2m')
  expect(yearAndRuntime({ year: null, runtimeMinutes: 45 })).toBe('0h 45m')
  expect(yearAndRuntime({ year: 1973, runtimeMinutes: null })).toBe('1973')
})
