import { describe, expect, it } from 'vitest'
import type { MovieNightSession, MovieNightWatched } from '@mcu/shared/movie-night'

import { tripFixture } from '@/pages/cinema-trip-fixture'

import { loggedWords, questionOn, questionOnTrip, questionWords, sawWords, stillAsking, watchKey, whenItWas } from './did-you-watch'

// Sunday morning in London.
const now = Date.parse('2026-12-20T09:00:00Z')
const CRAIG = { id: 'craig', displayName: 'Craig' }
const MARK = { id: 'mark', displayName: 'Mark' }
const SAM = { id: 'sam', displayName: 'Sam' }
const ask = (changes: object = {}) => ({
  sessionId: 'n', movieId: 'm', title: '1917', posterPath: null, day: '2026-12-19', plannedStart: null, withNames: ['Mark'], watchedNames: [], justYou: false, ...changes,
})
const said = (changes: object = {}): MovieNightWatched => ({ day: '2026-12-19', asked: false, justYou: false, you: true, canUndo: true, by: [CRAIG, MARK], viewing: null, ...changes })

describe('when it was (AL5, #422)', () => {
  it('is last night, or yesterday for an afternoon, and after that the day', () => {
    expect(whenItWas('2026-12-19', null, now)).toBe('last night')
    expect(whenItWas('2026-12-19', '2026-12-19T20:00:00Z', now)).toBe('last night')
    expect(whenItWas('2026-12-19', '2026-12-19T14:30:00Z', now)).toBe('yesterday')
    expect(whenItWas('2026-12-18', '2026-12-18T20:00:00Z', now)).toBe('on Fri 18 Dec')
    expect(whenItWas('2025-12-31', null, Date.parse('2026-01-02T09:00:00Z'))).toBe('on Wed 31 Dec 2025')
  })
})

describe('the question (AL5, #422)', () => {
  it('asks for everyone who was in', () => {
    expect(questionWords(ask(), now)).toEqual({ title: 'Did you watch 1917 last night?', detail: 'With Mark', yes: 'Yes, log it for us both', no: 'We didn’t' })
    expect(questionWords(ask({ withNames: ['Mark', 'Sam'] }), now)).toMatchObject({ detail: 'With Mark and Sam', yes: 'Yes, log it for us all' })
  })

  it('asks for you alone with nobody else in, or once somebody has answered for themselves', () => {
    expect(questionWords(ask({ withNames: [], justYou: true }), now)).toEqual({ title: 'Did you watch 1917 last night?', detail: '', yes: 'Yes, log it', no: 'I didn’t' })
    expect(questionWords(ask({ watchedNames: ['Mark'], justYou: true }), now)).toEqual({ title: 'Mark watched 1917 last night. Did you?', detail: '', yes: 'Yes, log it', no: 'I didn’t' })
    // Who else was there is still said while any of them has not been.
    expect(questionWords(ask({ withNames: ['Mark', 'Sam'], watchedNames: ['Mark'], justYou: true }), now).detail).toBe('With Mark and Sam')
  })

  it('is the same on the night’s own page, with the people who were in', () => {
    const film = { suggestionId: 's', movieId: 'm', title: '1917', posterPath: null }
    const night = (changes: object = {}) => ({
      id: 'n', plannedStart: null, people: [{ ...CRAIG, isIn: true }, { ...MARK, isIn: true }, { ...SAM, isIn: false }],
      match: film, settled: { film }, watched: said({ asked: true, you: null, by: [] }), ...changes,
    }) as unknown as MovieNightSession
    expect(questionOn(night(), 'craig')).toEqual(ask())
    expect(questionOn(night({ watched: said({ asked: true, you: null, justYou: true, by: [MARK] }) }), 'craig')).toMatchObject({ watchedNames: ['Mark'], justYou: true })
    expect(questionOn(night({ watched: null }), 'craig')).toBeNull()
    expect(questionOn(night({ match: null, settled: null }), 'craig')).toBeNull()
  })
})

describe('what was said (AL5, #422)', () => {
  it('names who it was logged for', () => {
    expect(loggedWords(said(), 'craig')).toBe('Logged for you and Mark')
    expect(loggedWords(said({ by: [CRAIG, MARK, SAM] }), 'mark')).toBe('Logged for you, Craig and Sam')
    expect(loggedWords(said({ by: [CRAIG] }), 'craig')).toBe('Logged in your diary')
  })

  it('is asked until there is an answer', () => {
    expect([undefined, null, said({ asked: true }), said()].map(stillAsking)).toEqual([true, true, true, false])
  })
})

describe('after a cinema trip (AN2, #430)', () => {
  const trip = (watched: MovieNightWatched | null) => {
    const base = tripFixture()
    return tripFixture({
      status: 'past',
      // Mark reading and going; Alex can't make it.
      invitees: base.invitees.map((person) => ({ ...person, reply: person.isYou ? 'going' as const : 'notGoing' as const })),
      watched,
    })
  }

  it('asks in a night\'s words, of everyone going but the reader, at the showing\'s time', () => {
    expect(questionOnTrip(trip(null))).toBeNull()
    const asked = questionOnTrip(trip(said({ asked: true, you: null, by: [], day: '2026-11-03' })))
    expect(asked).toMatchObject({ title: 'A returning favourite', withNames: ['Craig'], watchedNames: [], day: '2026-11-03', plannedStart: '2026-11-03T21:00:00Z' })
    expect(asked?.sessionId).toBeUndefined()
    expect(questionWords(asked!, Date.parse('2026-11-04T09:00:00Z')).title).toBe('Did you watch A returning favourite last night?')
    const after = questionOnTrip(trip(said({ asked: true, justYou: true, by: [{ id: 'c', displayName: 'Craig' }] })))
    expect(after?.watchedNames).toEqual([])
    expect(questionWords(after!).yes).toBe('Yes, log it')
  })

  it('says who saw it, the reader first', () => {
    expect(sawWords(said(), 'craig')).toBe('You and Mark saw it')
    expect(sawWords(said({ by: [CRAIG, MARK, SAM] }), 'mark')).toBe('You, Craig and Sam saw it')
    expect(sawWords(said({ by: [CRAIG] }), 'craig')).toBe('You saw it')
  })

  it('keeps a trip and a night apart in one list, a night\'s key as it always was', () => {
    expect(watchKey(ask())).toBe('n')
    expect(watchKey({ ...ask(), sessionId: undefined, tripId: 'n' })).toBe('trip:n')
  })
})
