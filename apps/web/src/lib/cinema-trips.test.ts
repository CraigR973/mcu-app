import { describe, expect, it } from 'vitest'
import type { CinemaTrip, NeedsYouTripItem } from '@mcu/shared'

import { detailFixture, ODEON, showingFixture, VUE } from '../pages/cinema-films-fixture'
import { tripFixture } from '../pages/cinema-trip-fixture'
import { ApiError, NetworkError } from './api'
import { aroundShowing, countTimes, eveningTimes, flagWords, nextTripWords, notToldYet, othersTripCopy, pickableTimes, pickedTime, REPLY_LABELS, TRIP_OFFLINE, tripClock, tripErrorMessage, tripIsSooner, tripLine, tripNeedsYouCopy, tripPath, tripsForFilm, tripTally, tripWhen } from './cinema-trips'

// AC5 (#345): the worked example, Wild Horse Nine on Mon 9 Nov at 20:10 at ODEON Glasgow Quay.
const MONDAY = '2026-11-09T20:10:00Z'
const id = '0a3282b1-50db-4af9-8d94-513dc8dd4bc3'

describe('a trip in words', () => {
  it('writes the time in the cinema’s own clock, as the push does', () => {
    expect(tripWhen(MONDAY)).toBe('Mon 9 Nov 20:10')
    expect(tripClock('2026-11-10T20:00:00Z', ['IMAX'])).toBe('20:00 IMAX')
    expect(tripClock('2026-11-10T20:00:00Z', ['Format.Projection.Digital'])).toBe('20:00')
    // British Summer Time: 19:00 UTC is 20:00 at the cinema.
    expect(tripClock('2026-07-01T19:00:00Z')).toBe('20:00')
    expect(tripLine({ startsAtUtc: MONDAY, formats: [], venueName: 'ODEON Glasgow Quay' })).toBe('Mon 9 Nov · 20:10 · ODEON Glasgow Quay')
    expect(tripPath(id)).toBe(`/movie-night/trips/${id}`)
  })

  it('says each reply, and counts the proposer as going', () => {
    expect(REPLY_LABELS.invited).toBe('No reply yet')
    expect(tripTally({ counts: { going: 1, notGoing: 0, anotherTime: 0, invited: 1 }, invitees: [] })).toBe('1 going · 1 no reply yet')
    expect(tripTally({ counts: { going: 2, notGoing: 1, anotherTime: 1, invited: 0 }, invitees: [] })).toBe('2 going · 1 can’t make it · 1 another time')
  })

  it('counts somebody who was never told apart from somebody who has not replied (AL3, #422)', () => {
    const told = { state: 'told' as const, at: '2026-11-03T12:00:00Z', why: null }
    const missed = { state: 'notTold' as const, at: null, why: 'noPhone' as const }
    const [first, second] = tripFixture().invitees
    const trip = (...states: CinemaTrip['invitees'][number]['told'][]) => ({
      counts: { going: 1, notGoing: 0, anotherTime: 0, invited: states.length },
      invitees: states.map((state, n) => ({ ...(n % 2 ? second : first), told: state })),
    })
    expect(tripTally(trip(told, missed))).toBe('1 going · 1 no reply yet')
    expect(notToldYet(trip(told, missed))).toBe('Mark not told yet')
    expect(tripTally(trip(missed, missed))).toBe('1 going')
    expect(notToldYet(trip(missed, missed))).toBe('Alex and Mark not told yet')
    expect(notToldYet(trip(missed, missed, missed))).toBe('3 not told yet')
    expect(notToldYet(trip(told, null))).toBeNull()
  })

  it('says what the live programme says about the time, and asks the proposer to act only when it is gone', () => {
    expect(flagWords('unconfirmed', 'ODEON Glasgow Quay')).toEqual({ line: 'Not on ODEON Glasgow Quay’s latest listing. It may have been withdrawn.', ask: null })
    expect(flagWords('withdrawn', 'ODEON Glasgow Quay')).toEqual({ line: 'ODEON Glasgow Quay no longer lists this time.', ask: 'Pick another time or cancel.' })
    expect(flagWords('cancelled', 'ODEON Glasgow Quay')).toEqual({ line: 'ODEON Glasgow Quay has cancelled this showing.', ask: 'Pick another time or cancel.' })
  })

  it('words each Needs you item and opens the trip', () => {
    const base: NeedsYouTripItem = {
      kind: 'tripInvite', tripId: id, filmTitle: 'Wild Horse Nine', posterPath: null, venueName: 'ODEON Glasgow Quay',
      venueTimezone: 'Europe/London', startsAtUtc: MONDAY, proposerName: 'Craig', fromName: null, flag: null, owner: null, told: null,
    }
    expect(tripNeedsYouCopy(base)).toEqual({ title: 'Craig invited you: Wild Horse Nine, Mon 9 Nov 20:10', detail: 'ODEON Glasgow Quay', to: tripPath(id) })
    // AE8 (#355): another keeper's item, as the reader reads it.
    expect(othersTripCopy(base, 'Mark', 'Craig').title).toBe('Mark hasn’t replied: Wild Horse Nine, Mon 9 Nov 20:10')
    expect(othersTripCopy({ ...base, told: { state: 'notTold', at: null, why: 'noPhone' } }, 'Mark', 'Craig').title).toBe('Mark hasn’t been told yet: Wild Horse Nine, Mon 9 Nov 20:10')
    expect(othersTripCopy({ ...base, kind: 'tripSuggestion', fromName: 'Craig' }, 'Mark', 'Craig')).toMatchObject({ title: 'You suggest another time for Wild Horse Nine', detail: 'Mark to answer · Mon 9 Nov 20:10 · ODEON Glasgow Quay' })
    expect(othersTripCopy({ ...base, kind: 'tripSuggestion', fromName: 'Alex' }, 'Mark', 'Craig').title).toBe('Alex suggests another time for Wild Horse Nine')
    expect(tripNeedsYouCopy({ ...base, kind: 'tripSuggestion', fromName: 'Mark' }).title).toBe('Mark suggests another time for Wild Horse Nine')
    expect(tripNeedsYouCopy({ ...base, kind: 'tripWithdrawn', flag: 'withdrawn' })).toEqual({
      title: 'ODEON Glasgow Quay no longer lists your Wild Horse Nine time', detail: 'Pick another time or cancel.', to: tripPath(id),
    })
  })

  it('writes Home’s top slot, and gives it to the trip only when the trip is sooner', () => {
    const trip = { tripId: id, filmTitle: 'Wild Horse Nine', venueName: 'ODEON Glasgow Quay', venueTimezone: 'Europe/London', startsAtUtc: MONDAY, withNames: ['Mark'] }
    expect(nextTripWords(trip).sentence).toBe('Next: Wild Horse Nine, Mon 9 Nov 20:10 at ODEON Glasgow Quay, with Mark')
    expect(nextTripWords({ ...trip, withNames: [] }).detail).toBe('Mon 9 Nov 20:10 at ODEON Glasgow Quay')
    const screening = (plannedStart: string) => ({ sessionId: id, plannedStart, withNames: [], matchTitle: null, settled: false })
    expect(tripIsSooner(trip, null)).toBe(true)
    expect(tripIsSooner(trip, screening('2026-11-10T19:00:00Z'))).toBe(true)
    expect(tripIsSooner(trip, screening('2026-11-09T19:00:00Z'))).toBe(false)
    expect(tripIsSooner(null, null)).toBe(false)
  })

  it('says a write offline is for when there is signal, and keeps the API’s own refusal', () => {
    expect(tripErrorMessage(new NetworkError('You are offline.', false), 'x')).toBe(TRIP_OFFLINE)
    expect(tripErrorMessage(new ApiError('The trip has moved. Check the new time and reply again.', 409), 'x'))
      .toBe('The trip has moved. Check the new time and reply again.')
  })
})

describe('the times a trip can take', () => {
  it('are the page’s confirmed times still to start, by day then cinema, less the one excluded', () => {
    const detail = detailFixture()
    detail.showings.push(
      showingFixture(4, VUE, '2026-11-04T19:00:00Z', { confirmation: 'unconfirmed' }),
      showingFixture(5, ODEON, '2026-11-03T16:00:00Z'),
    )
    const now = Date.parse('2026-11-03T17:00:00Z')
    const days = pickableTimes(detail, now, detail.showings[1]?.id)
    expect(days.map(({ day, cinemas }) => [day, cinemas.map(({ venue, showings }) => [venue.id, showings.map((s) => s.id)])])).toEqual([
      ['2026-11-03', [[VUE, [detail.showings[0]?.id]]]],
      ['2026-11-04', [[ODEON, [detail.showings[2]?.id]]]],
    ])
  })

  it('an evening starts at five on the cinema’s own clock, summer time included (AL1)', () => {
    const at = (...times: string[]) => pickableTimes({ ...detailFixture(), showings: times.map((time, n) => showingFixture(n + 10, n % 2 ? VUE : ODEON, time)) }, 0)
    const winter = at('2026-11-04T16:59:00Z', '2026-11-04T17:00:00Z', '2026-11-04T21:15:00Z')[0]?.cinemas ?? []
    expect(countTimes(winter)).toBe(3)
    expect(eveningTimes(winter).map(({ venue, showings }) => [venue.id, showings.map((s) => s.startsAtUtc)])).toEqual([[VUE, ['2026-11-04T17:00:00Z']], [ODEON, ['2026-11-04T21:15:00Z']]]
      .sort((a, b) => Number(a[0] === VUE) - Number(b[0] === VUE)))
    // 16:30 UTC in July is 17:30 at the cinema.
    expect(countTimes(eveningTimes(at('2026-07-01T15:30:00Z', '2026-07-01T16:30:00Z')[0]?.cinemas ?? []))).toBe(1)
  })

  it('a time being changed opens on its own day and cinema, and on the whole day for a matinée (AL1)', () => {
    expect(aroundShowing({ startsAtUtc: MONDAY, venueId: ODEON })).toEqual({ day: '2026-11-09', venueId: ODEON, whole: false })
    expect(aroundShowing({ startsAtUtc: '2026-11-09T14:00:00Z', venueId: null })).toEqual({ day: '2026-11-09', venueId: null, whole: true })
  })

  it('says the time picked and its cinema, and nothing once the film no longer has it (AL1)', () => {
    const detail = detailFixture()
    const days = pickableTimes(detail, 0)
    expect(pickedTime(days, detail.showings[0]?.id ?? '')).toEqual({ when: 'Tue 3 Nov · 20:00 IMAX', venue: 'Vue Glasgow St Enoch' })
    expect(pickedTime(days, null)).toBeNull()
    expect(pickedTime(pickableTimes(detail, Date.parse('2026-11-03T20:30:00Z')), detail.showings[0]?.id ?? '')).toBeNull()
  })

  it('a film page lists the trips proposed on it, or at one of its showings', () => {
    const trip = (filmKey: string, showingId: string | null) => ({ filmKey, showing: { showingId } }) as unknown as CinemaTrip
    const own = trip('tmdb-1417', null)
    const listed = trip(`listing-${id}`, 'showing-1')
    const elsewhere = trip('tmdb-2001', 'showing-9')
    expect(tripsForFilm([own, listed, elsewhere], 'tmdb-1417', new Set(['showing-1']))).toEqual([own, listed])
  })
})
