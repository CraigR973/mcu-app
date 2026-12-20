import { describe, expect, it } from 'vitest'
import type { MovieNightCandidate, MovieNightSession } from '@mcu/shared/movie-night'

import {
  addedSince, agreedOn, andMore, askedFor, canTurnOn, endWords, filmHeading, finishedLine, hasStarted, howItWorks, inLine, lapsedLine, nightStage, notOpened,
  notOpenedLine, quietLine, settledLine, waitingFor, wasCalledOff, whenWords, whoChose, type NightStage,
} from './night-stage'

const now = Date.parse('2026-12-19T20:00:00Z')
const person = (id: string, displayName: string, changes: object = {}) => ({
  id, displayName, invited: id !== 'craig', added: 0, lastSeen: '2026-12-19T19:58:00Z', choosingNow: false, told: null, isIn: true, doneAt: null, cantMakeIt: false, ...changes,
})
const YOU = person('craig', 'Craig')
const MARK = person('mark', 'Mark')
/** Asked, and has not opened it. */
const SAM = person('sam', 'Sam', { isIn: false, lastSeen: null })
const DONE = { doneAt: '2026-12-19T19:50:00Z' }
const OUT = { cantMakeIt: true, isIn: false }
const film = (title: string) => ({ suggestionId: title, movieId: title, title, year: 1995, posterPath: null, runtimeMinutes: 170, places: [], loggedAt: null })
const night = (changes: object = {}) => ({
  id: 'n', status: 'open', startedById: 'craig', plannedStart: null, createdAt: '2026-12-19T19:00:00Z', endedAt: null, people: [YOU, MARK, SAM],
  match: null, matches: [], closest: null, settled: null, lapsed: [], ...changes,
}) as unknown as MovieNightSession

describe('nightStage — which screen a night is (AL4, #422)', () => {
  const stage = (changes: object, you = 'craig', kept: string[] = []): NightStage => nightStage(night(changes), you, new Set(kept))
  const agreed = { match: film('Heat'), matches: [film('Heat')] }

  it('goes from picking, to finished, to what everyone agreed on, to the film', () => {
    expect(stage({})).toBe('choosing')
    expect(stage({ people: [{ ...YOU, ...DONE }, MARK] })).toBe('done')
    expect(stage(agreed)).toBe('match')
    expect(stage({ closest: [] })).toBe('closest')
    expect(stage({ ...agreed, settled: { film: film('Heat'), at: '2026-12-19T20:00:00Z', by: null } })).toBe('settled')
    expect(stage({ ...agreed, status: 'ended' })).toBe('over')
  })

  it('is each person’s own: one is finished while another is picking, and one can’t make it', () => {
    const people = [{ ...YOU, ...DONE }, MARK, { ...SAM, ...OUT }]
    expect(stage({ people })).toBe('done')
    expect(stage({ people }, 'mark')).toBe('choosing')
    expect(stage({ people }, 'sam')).toBe('out')
    // Settled is for everybody, whoever can make it.
    expect(stage({ people, settled: { film: film('Heat'), at: null, by: null } }, 'sam')).toBe('settled')
  })

  it('goes back to picking past a match that was set aside, until there is another', () => {
    expect(stage(agreed, 'craig', ['Heat'])).toBe('choosing')
    expect(stage({ matches: [film('Alien'), film('Heat')] }, 'craig', ['Heat'])).toBe('match')
  })

  it('reads a night cached before AL4, which carries none of it', () => {
    const old = { id: 'n', status: 'open', people: [{ id: 'craig', displayName: 'Craig' }], match: film('Heat') } as unknown as MovieNightSession
    expect(nightStage(old, 'craig', new Set())).toBe('match')
    expect(nightStage({ ...old, match: null }, 'craig', new Set())).toBe('choosing')
    expect(agreedOn(old).map((one) => one.title)).toEqual(['Heat'])
  })
})

describe('what somebody who was asked reads (AL4, #422)', () => {
  it('is who wants a film, and for when', () => {
    expect(askedFor(night(), 'mark', now)).toBe('Craig wants a film for tonight')
    expect(askedFor(night({ plannedStart: '2026-12-26T20:30:00Z' }), 'mark', now)).toBe('Craig wants a film for Sat 26 Dec')
    expect(howItWorks(night(), now)).toBe('Pick every film you’d happily watch. When you all pick the same one, that’s tonight’s film. Picks stay private until then.')
    expect(howItWorks(night({ plannedStart: '2026-12-26T20:30:00Z' }), now)).toContain('that’s the film.')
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

describe('once you have finished (AL4, #422)', () => {
  it('says how many you picked, and that a match needs one', () => {
    expect(finishedLine(3)).toBe('You picked 3. You’ll be told the moment there’s a match.')
    expect(finishedLine(3, 'noPhone')).toBe('You picked 3. Your phone isn’t getting notifications, so look back here for a match.')
    expect(finishedLine(0)).toBe('You didn’t pick any, so there can’t be a match unless you do.')
    expect(finishedLine(0, 'noPhone')).toBe(finishedLine(0))
  })

  it.each([
    ['cannotReach', 'Your phone isn’t getting notifications', true],
    ['switchedOff', 'Your movie night notifications are off', true],
    ['quietHours', 'It’s your quiet hours', false],
    ['dailyRoundUp', 'Your notifications come once a day', false],
  ] as const)('promises no word of a match it would not bring at once: %s (#429)', (because, words, fixable) => {
    expect(finishedLine(1, because)).toBe(`You picked 1. ${words}, so look back here for a match.`)
    expect(canTurnOn(because)).toBe(fixable)
  })

  it('offers nothing to turn on to somebody who will be told', () => {
    expect([canTurnOn(null), canTurnOn(undefined)]).toEqual([false, false])
  })

  it('waits for whoever is in and still picking, and never for somebody who has not opened it or can’t make it', () => {
    const here = { ...MARK, choosingNow: true }
    const away = person('robin', 'Robin')
    const waiting = waitingFor(night({ people: [YOU, here, away, SAM, person('jo', 'Jo', DONE), person('kim', 'Kim', OUT)] }), 'craig')
    expect(waiting.choosing.map((one) => one.displayName)).toEqual(['Mark'])
    expect(waiting.quiet.map((one) => one.displayName)).toEqual(['Robin'])
    expect(quietLine(away as never)).toBe('Robin was last here at 19:58 and hasn’t finished picking.')
  })

  it('names who has not opened it', () => {
    expect(notOpenedLine(notOpened(night(), 'craig'))).toBe('Sam hasn’t opened it yet.')
    expect(notOpenedLine(notOpened(night({ people: [YOU, SAM, { ...SAM, id: 'robin', displayName: 'Robin' }] }), 'craig'))).toBe('Sam and Robin haven’t opened it yet.')
    expect(notOpened(night({ people: [YOU, { ...SAM, ...OUT }] }), 'craig')).toEqual([])
  })

  it('finds the films somebody else has put forward since, and not twice', () => {
    const card = (title: string, suggestedById: string | null, suggestedAt: string | null) => ({ suggestionId: title, title, suggestedById, suggestedAt }) as unknown as MovieNightCandidate
    const me = { ...YOU, ...DONE } as never
    const cards = [
      card('Since', 'mark', '2026-12-19T19:55:00Z'), card('Before', 'mark', '2026-12-19T19:40:00Z'),
      card('Mine', 'craig', '2026-12-19T19:56:00Z'), card('Dealt', null, null),
    ]
    expect(addedSince(night(), cards, me).map((one) => one.title)).toEqual(['Since'])
    expect(addedSince(night(), cards, YOU as never)).toEqual([])
    // Already on the screen, with who picked it.
    expect(addedSince(night({ closest: [{ film: film('Since'), pickedBy: [] }] }), cards, me)).toEqual([])
  })
})

describe('what everyone came to (AL4, #422)', () => {
  it('says who picked a film that came close, to each as themselves', () => {
    const near = (...ids: string[]) => ({ film: film('Heat'), pickedBy: ids.map((id) => ({ id, displayName: { craig: 'Craig', mark: 'Mark', sam: 'Sam' }[id] ?? id })) }) as never
    expect(whoChose(near('craig'), 'craig')).toBe('You picked it')
    expect(whoChose(near('mark'), 'craig')).toBe('Mark picked it')
    expect(whoChose(near('craig', 'mark', 'sam'), 'mark')).toBe('You, Craig and Sam picked it')
  })

  it('says when a film they were told of is no longer agreed on, and why', () => {
    expect(lapsedLine(night(), 'craig')).toBeNull()
    expect(lapsedLine(night({ lapsed: ['Heat'] }), 'craig')).toBe('Heat isn’t a match any more: not everyone who’s in has picked it.')
    expect(lapsedLine(night({ lapsed: ['Heat', 'Alien', 'Brazil'] }), 'craig')).toBe('Heat and 2 more aren’t matches any more: not everyone who’s in has picked them.')
    expect(lapsedLine(night({ lapsed: ['Heat'], people: [YOU, { ...MARK, ...OUT }, SAM] }), 'craig')).toBe('Heat isn’t a match any more: nobody else is in.')
    expect(andMore(['Heat'])).toBe('Heat')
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
    expect(line({ isIn: false })).toEqual({ words: 'Not opened yet', tone: 'quiet' })
    expect(line({ isIn: false, ...told('told', { at: '2026-12-19T19:14:00Z' }) })).toEqual({ words: 'Told 19:14', tone: 'quiet' })
  })

  it('says whose choice it was and who knows', () => {
    const settled = (by: string | null, people: object[]) => night({ people, settled: { film: film('Heat'), at: '2026-12-19T20:00:00Z', by: by ? { id: by, displayName: by === 'mark' ? 'Mark' : 'Craig' } : null } })
    const knows = { ...MARK, ...told('told', { at: '2026-12-19T20:00:00Z' }) }
    const next = 'Picking is closed, and tomorrow the app asks if you watched it.'
    expect(settledLine(settled('craig', [YOU, knows, SAM]), 'craig', now)).toBe(`Mark has been told. ${next}`)
    expect(settledLine(settled('craig', [YOU, knows]), 'mark', now)).toBe(`Craig settled on it. ${next}`)
    expect(settledLine(settled('mark', [YOU, MARK, { ...SAM, isIn: true, ...told('told') }]), 'craig', now)).toBe(`Mark settled on it. Sam has been told. ${next}`)
    // Nobody is said to know who does not.
    expect(settledLine(settled('craig', [YOU, { ...MARK, ...told('held') }]), 'craig', now)).toBe(next)
  })

  it('says when it will ask whether you watched it, to whoever it will ask (AL5, #422)', () => {
    const settled = { settled: { film: film('Heat'), at: '2026-12-19T20:00:00Z', by: { id: 'craig', displayName: 'Craig' } } }
    expect(settledLine(night({ ...settled, plannedStart: '2026-12-26T20:00:00Z' }), 'craig', now)).toBe('Picking is closed, and the app asks the morning after if you watched it.')
    expect(settledLine(night({ ...settled, people: [{ ...YOU, ...OUT }, MARK] }), 'craig', now)).toBe('Picking is closed.')
    // Logged already, by an older version of the app: there is nothing left to ask.
    expect(settledLine(night({ ...settled, watched: { asked: false } }), 'craig', now)).toBe('Picking is closed.')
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
    expect(endWords(night(), 'craig', now)).toBe('Nobody can pick any more after that. The films and everyone’s picks are kept, under Past nights.')
    expect(endWords(night({ ...settled, plannedStart: '2026-12-19T19:30:00Z' }), 'craig', now)).toBe('It’s taken off what’s coming up. Tomorrow the app still asks if you watched Heat.')
    // Whoever started it can end it though they can't make it themselves, and is not asked.
    expect(endWords(night({ ...settled, people: [{ ...YOU, ...OUT }, MARK] }), 'craig', now)).toBe('It’s taken off what’s coming up. Tomorrow the app still asks whoever was in if they watched Heat.')
    expect([hasStarted(night(), now), hasStarted(night(later), now)]).toEqual([true, false])
  })

  it('was called off only if it ended before its time', () => {
    expect(wasCalledOff(night({ ...later, endedAt: '2026-12-20T10:00:00Z' }))).toBe(true)
    expect(wasCalledOff(night({ ...later, endedAt: '2026-12-26T23:00:00Z' }))).toBe(false)
    expect(wasCalledOff(night({ endedAt: '2026-12-20T10:00:00Z' }))).toBe(false)
    expect(wasCalledOff(night(later))).toBe(false)
  })
})
