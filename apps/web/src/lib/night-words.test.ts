import { describe, expect, it } from 'vitest'
import type { NightInProgress, NightInvite } from '@mcu/shared'
import type { MovieNightCandidate, MovieNightSession } from '@mcu/shared/movie-night'

import { inviteWords, matchKey, nightTitle, pickedLine, progressWords, turnedDownWords, whatToDo, whoPicked, whyHere, yearAndRuntime } from './night-words'

const CRAIG = '11111111-1111-4111-8111-111111111111'
const person = (id: string, displayName: string, changes = {}) => ({ id, displayName, invited: false, added: 0, lastSeen: null, choosingNow: false, told: null, isIn: true, doneAt: null, cantMakeIt: false, ...changes })
const YOU = person(CRAIG, 'Craig')
const MARK = person('mark', 'Mark')
const SAM = person('sam', 'Sam')
const night = (changes: Partial<MovieNightSession> = {}) => ({
  id: 'n', status: 'open', filters: {}, plannedStart: null, createdAt: '2026-12-19T19:00:00Z', endedAt: null, people: [YOU, MARK], ...changes,
}) as unknown as MovieNightSession
const card = (changes: Partial<MovieNightCandidate> = {}) => ({
  suggestionId: 's', movieId: 'm', title: 'Heat', suggestedBy: null, suggestedById: null, streamingOn: [], people: [], dealtAs: null, ...changes,
}) as unknown as MovieNightCandidate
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
    sessionId: 'n', withNames: ['Mark'], films: 13, yourPicks: 3, state: 'choosing', matchTitle: null, plannedStart: null, createdAt: '2026-12-19T19:00:00Z', others: 0, ...changes,
  })

  it('says who asked, when, who else and how many films', () => {
    expect(inviteWords(invite(), now)).toEqual({ title: 'Craig asked you to a movie night', detail: 'Tonight, with Sam. 13 films to pick from.' })
    expect(inviteWords(invite({ withNames: [], films: 1 }), now).detail).toBe('Tonight. 1 film to pick from.')
    expect(inviteWords(invite({ withNames: ['Sam', 'Robin'], films: 0 }), now).detail).toBe('Tonight, with Sam and Robin.')
    // A planned night has its day and its time, in UK time.
    expect(inviteWords(invite({ plannedStart: '2026-12-26T20:00:00Z' }), now).detail).toBe('Sat 26 Dec at 20:00, with Sam. 13 films to pick from.')
    expect(inviteWords(invite({ plannedStart: '2026-12-19T21:00:00Z' }), now).detail).toBe('Tonight at 21:00, with Sam. 13 films to pick from.')
  })

  it('says the film once one is settled on, and who can see you can’t make it (AL4)', () => {
    expect(inviteWords(invite({ settledOn: 'Heat' }), now).detail).toBe('Tonight, with Sam. The film is Heat.')
    expect(turnedDownWords(invite(), now)).toBe('Craig can see you can’t make it tonight.')
    expect(turnedDownWords(invite({ plannedStart: '2026-12-26T20:00:00Z' }), now)).toBe('Craig can see you can’t make it on Sat 26 Dec.')
  })

  it('says where a night has got to (AL4)', () => {
    const detail = (changes: Partial<NightInProgress>) => progressWords(going(changes), now).detail
    expect(detail({ state: 'done' })).toBe('You picked 3 · waiting for the others')
    expect(detail({ state: 'done', yourPicks: 0 })).toBe('You’re done · waiting for the others')
    expect(detail({ state: 'closest' })).toBe('No match yet. See what came closest')
    expect(detail({ state: 'match', matchTitle: 'Heat' })).toBe('It’s a match: Heat')
    expect(detail({ state: 'settled', matchTitle: 'Heat' })).toBe('The film is Heat')
  })

  it('says how far you have got once you have opened it, or what it matched on', () => {
    expect(progressWords(going(), now)).toEqual({ title: 'Tonight with Mark', detail: '13 films · you’ve picked 3' })
    expect(progressWords(going({ yourPicks: 0 }), now).detail).toBe('13 films · nothing picked yet')
    expect(progressWords(going({ matchTitle: 'Heat' }), now).detail).toBe('It’s a match: Heat')
    expect(progressWords(going({ withNames: [], films: 0, yourPicks: 0 }), now)).toEqual({ title: 'Tonight, just you so far', detail: 'No films yet' })
  })
})

describe('whatToDo', () => {
  const dealt = (count: number) => Array.from({ length: count }, (_, n) => card({ suggestionId: String(n) }))

  it('says where the films came from, then how a night works', () => {
    expect(whatToDo(night({ filters: { underTwoHours: true } }), [card({ suggestedBy: 'Mark' }), ...dealt(10)]))
      .toBe('Ten from the shelf, under two hours. Pick every one you’d happily watch. Picks stay private until you match.')
    expect(whatToDo(night({ filters: { genre: 'Science Fiction', fourK: true, inNeitherDiary: true } }), dealt(4)))
      .toBe('Four science fiction films from the shelf, in 4K, in nobody’s diary. Pick every one you’d happily watch. Picks stay private until you match.')
  })

  it('counts past ten in figures, as an older night dealt thirty, and leaves the shelf out with nothing dealt', () => {
    expect(whatToDo(night(), dealt(30))).toMatch(/^30 from the shelf\./)
    expect(whatToDo(night(), [card({ suggestedBy: 'Mark' })])).toBe('Pick every one you’d happily watch. Picks stay private until you match.')
  })
})

describe('pickedLine', () => {
  it('is a count, and says when somebody has not opened it', () => {
    expect(pickedLine({ ...MARK, added: 3 }, false, false)).toBe('3 picked')
    expect(pickedLine({ ...MARK, lastSeen: '2026-12-19T19:30:00Z' }, false, false)).toBe('No picks yet')
    expect(pickedLine(MARK, false, false)).toBe('Not opened yet')
    expect(pickedLine(YOU, true, false)).toBe('No picks yet')
    expect(pickedLine(MARK, false, true)).toBe('Never opened it')
    expect(pickedLine({ ...MARK, lastSeen: '2026-12-19T19:30:00Z' }, false, true)).toBe('No picks')
  })

  it('says who can’t make it, in place of their picks (AL4, #422)', () => {
    expect(pickedLine({ ...MARK, added: 3, cantMakeIt: true }, false, false)).toBe('Can’t make it')
    expect(pickedLine({ ...MARK, added: 3, cantMakeIt: true }, false, true)).toBe('Couldn’t make it')
  })

  it('reads a night cached before AE10, which carries none of it', () => {
    expect(pickedLine({ id: 'mark', displayName: 'Mark', invited: true } as never, false, false)).toBe('Not opened yet')
  })
})

describe('whyHere', () => {
  it('says whose idea a film is, to them as theirs', () => {
    expect(whyHere(card({ suggestedBy: 'Craig', suggestedById: CRAIG }), CRAIG)).toBe('Your idea')
    expect(whyHere(card({ suggestedBy: 'Craig', suggestedById: CRAIG }), 'mark')).toBe('Craig’s idea')
    // A list cached before AL2 has a name and no id: a name is still right.
    expect(whyHere({ ...card({ suggestedBy: 'Craig' }), suggestedById: undefined } as never, CRAIG)).toBe('Craig’s idea')
  })

  it('says where a film nobody owns can be watched', () => {
    expect(whyHere(card({ movieId: null, suggestedBy: 'Mark', streamingOn: ['MUBI', 'Now'] }), CRAIG)).toBe('Mark’s idea · on MUBI, Now')
    expect(whyHere(card({ movieId: null, suggestedBy: 'Mark' }), CRAIG)).toBe('Mark’s idea · not on the shelf')
  })

  it('says why the night dealt the rest', () => {
    const seenBy = (rating: number | null) => ({ personId: 'mark', personName: 'Mark', lastWatchedAt: null, personalRating: rating })
    expect(whyHere(card({ dealtAs: 'worthARewatch', people: [seenBy(4.5), seenBy(3)] }), CRAIG)).toBe('Worth a rewatch · Mark 4.5/5')
    expect(whyHere(card({ dealtAs: 'inNeitherDiary', people: [seenBy(null), seenBy(null)] }), CRAIG)).toBe('In nobody’s diary')
    expect(whyHere(card({ dealtAs: 'inNeitherDiary', people: [seenBy(null)] }), CRAIG)).toBe('Not in your diary')
    expect(whyHere(card(), CRAIG)).toBe('From the shelf')
  })
})

it('names everyone who picked a match, to each person as themselves', () => {
  expect(whoPicked(night(), CRAIG)).toBe('You and Mark both picked')
  expect(whoPicked(night({ people: [YOU, MARK, SAM] }), 'sam')).toBe('You, Craig and Mark all picked')
  // AL4 (#422): a match is everyone who is in, so nobody else is said to have picked it.
  expect(whoPicked(night({ people: [YOU, MARK, { ...SAM, isIn: false }] }), CRAIG)).toBe('You and Mark both picked')
})

it('tells one match from another, with or without a page here', () => {
  const match = (changes: object) => ({ movieId: null, title: 'Heat', year: 1995, ...changes }) as never
  expect(matchKey(match({ movieId: 'm' }))).toBe('m')
  // AL4: its card on the night, which two copies of one title do not share.
  expect(matchKey(match({ movieId: 'm', suggestionId: 's' }))).toBe('s')
  expect(matchKey(match({}))).not.toBe(matchKey(match({ year: 1986 })))
})

it('writes a year and a running time, or whichever is known', () => {
  expect(yearAndRuntime({ year: 1973, runtimeMinutes: 122 })).toBe('1973 · 2h 2m')
  expect(yearAndRuntime({ year: null, runtimeMinutes: 45 })).toBe('0h 45m')
  expect(yearAndRuntime({ year: 1973, runtimeMinutes: null })).toBe('1973')
})
