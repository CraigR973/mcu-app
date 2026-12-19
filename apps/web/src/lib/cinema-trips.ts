import type { CinemaFilmDetail, CinemaTrip, NeedsYouTripItem, NextScreening, NextTrip, TripReply, TripShowingFlag } from '@mcu/shared'

import { showingFormats, type ProgrammeShowing, type ProgrammeVenue } from './cinemas'
import { describeError, classifyError } from './describe-error'
import { listNames } from './people'
import { shareLink } from './share'
import { untold } from './told'
import { formatLondonClock, formatWeekdayDate, londonDate } from './utils'

/**
 * Cinema trips in words — AC5 (#345). The wording Craig approved, in one place: a trip's time,
 * its replies, the flag the live programme raises, Needs you's items and Home's top slot.
 *
 * Times are the cinema's own (UK), as the film page writes them: every one is in Europe/London.
 */

/** Every push, card and Needs you item opens the trip's own page. */
export function tripPath(id: string): string {
  return `/movie-night/trips/${id}`
}

/** "Mon 9 Nov 20:10". */
export function tripWhen(startsAtUtc: string): string {
  return `${formatWeekdayDate(londonDate(Date.parse(startsAtUtc)))} ${formatLondonClock(startsAtUtc)}`
}

/** Formats worth a word after a time, "IMAX" or "IMAX · 3D"; plain digital says nothing. */
export function tripFormats(formats: string[]): string {
  return showingFormats(formats).filter((format) => format !== 'Digital projection').join(' · ')
}

/** "20:00 IMAX": a time with its formats, as a time chip says it. */
export function tripClock(startsAtUtc: string, formats: string[] = []): string {
  const words = tripFormats(formats)
  return words ? `${formatLondonClock(startsAtUtc)} ${words}` : formatLondonClock(startsAtUtc)
}

/** "Mon 9 Nov · 20:10 · ODEON Glasgow Quay": a trip's card line. */
export function tripLine(showing: Pick<CinemaTrip['showing'], 'startsAtUtc' | 'formats' | 'venueName'>): string {
  const day = formatWeekdayDate(londonDate(Date.parse(showing.startsAtUtc)))
  return `${day} · ${tripClock(showing.startsAtUtc, showing.formats)} · ${showing.venueName}`
}

/** A reply as the trip page and the cards say it. Invited reads "No reply yet"; since AL1 (#422)
 *  no reads "Can’t make it", as the push to the organiser always has. */
export const REPLY_LABELS: Record<TripReply, string> = {
  invited: 'No reply yet',
  going: 'Going',
  notGoing: 'Can’t make it',
  anotherTime: 'Another time',
}

/** The people asked to a trip whom nothing has reached yet (AL3, #422). */
export function untoldOn(trip: Pick<CinemaTrip, 'invitees'>): CinemaTrip['invitees'] {
  return trip.invitees.filter((person) => untold(person.told))
}

/** "1 going · 1 no reply yet": the proposer counts as going. Since AL3 somebody who has not been
 *  told is not somebody who has not replied: they are counted apart, by {@link notToldYet}. */
export function tripTally({ counts, invitees }: Pick<CinemaTrip, 'counts' | 'invitees'>): string {
  const silent = counts.invited - untoldOn({ invitees }).length
  return [
    `${String(counts.going)} going`,
    counts.notGoing ? `${String(counts.notGoing)} can’t make it` : null,
    counts.anotherTime ? `${String(counts.anotherTime)} another time` : null,
    silent > 0 ? `${String(silent)} no reply yet` : null,
  ].filter(Boolean).join(' · ')
}

/** "Robin not told yet"; past two people, how many. */
export function notToldYet(trip: Pick<CinemaTrip, 'invitees'>): string | null {
  const names = untoldOn(trip).map((person) => person.displayName)
  if (names.length === 0) return null
  return `${names.length > 2 ? String(names.length) : listNames(names)} not told yet`
}

/** A trip's own link, through the phone's share sheet (AL3). It opens for the people on it. */
export function shareTrip(trip: Pick<CinemaTrip, 'id' | 'filmTitle' | 'showing'>) {
  return shareLink({
    title: 'Cinema trip',
    text: `${trip.filmTitle}, ${tripWhen(trip.showing.startsAtUtc)}. Can you make it?`,
    url: `${window.location.origin}${tripPath(trip.id)}`,
  })
}

/** What the live programme says about the trip's time (#345 §3), and what the proposer is
 *  asked to do about it. */
export function flagWords(flag: TripShowingFlag, venueName: string): { line: string; ask: string | null } {
  if (flag === 'unconfirmed') return { line: `Not on ${venueName}’s latest listing. It may have been withdrawn.`, ask: null }
  if (flag === 'cancelled') return { line: `${venueName} has cancelled this showing.`, ask: 'Pick another time or cancel.' }
  return { line: `${venueName} no longer lists this time.`, ask: 'Pick another time or cancel.' }
}

/** A trip item in Needs you, and where it goes: always the trip's own page (#345 §6). */
export function tripNeedsYouCopy(item: NeedsYouTripItem): { title: string; detail: string; to: string } {
  const to = tripPath(item.tripId)
  const when = tripWhen(item.startsAtUtc)
  if (item.kind === 'tripInvite') {
    return { title: `${item.proposerName} invited you: ${item.filmTitle}, ${when}`, detail: item.venueName, to }
  }
  if (item.kind === 'tripSuggestion') {
    return { title: `${item.fromName ?? 'Someone'} suggests another time for ${item.filmTitle}`, detail: `${when} · ${item.venueName}`, to }
  }
  return { title: `${item.venueName} no longer lists your ${item.filmTitle} time`, detail: 'Pick another time or cancel.', to }
}

/** AE8 (#355): another keeper's trip item, as the reader reads it: theirs to act on, the trip
 *  open to read. ``you`` is the reader's own name, for a suggestion the reader made. */
export function othersTripCopy(item: NeedsYouTripItem, owner: string, you: string | undefined): { title: string; detail: string; to: string } {
  const to = tripPath(item.tripId)
  const when = tripWhen(item.startsAtUtc)
  if (item.kind === 'tripInvite') {
    const waiting = untold(item.told) ? 'hasn’t been told yet' : 'hasn’t replied'
    return { title: `${owner} ${waiting}: ${item.filmTitle}, ${when}`, detail: item.venueName, to }
  }
  if (item.kind === 'tripSuggestion') {
    const who = item.fromName && item.fromName === you ? 'You suggest' : `${item.fromName ?? 'Someone'} suggests`
    return { title: `${who} another time for ${item.filmTitle}`, detail: `${owner} to answer · ${when} · ${item.venueName}`, to }
  }
  return { title: `${item.venueName} no longer lists ${owner}’s ${item.filmTitle} time`, detail: `${owner} picks another time or cancels.`, to }
}

/** Home's top slot: "Next: Wild Horse Nine, Mon 9 Nov 20:10 at ODEON Glasgow Quay, with Mark". */
export function nextTripWords(trip: NextTrip): { detail: string; sentence: string } {
  const company = trip.withNames.length ? `, with ${trip.withNames.join(' and ')}` : ''
  const detail = `${tripWhen(trip.startsAtUtc)} at ${trip.venueName}${company}`
  return { detail, sentence: `Next: ${trip.filmTitle}, ${detail}` }
}

/** The top slot shows the next trip when it is sooner than the next planned screening. */
export function tripIsSooner(trip: NextTrip | null, screening: NextScreening | null): trip is NextTrip {
  return trip !== null && (screening === null || Date.parse(trip.startsAtUtc) < Date.parse(screening.plannedStart))
}

/** Trip writes are online only (#345 §2): they never join the offline queue. */
export const TRIP_OFFLINE = 'You’re offline. Reply when you have signal.'

/** A failed trip write in words: the API's own sentence for a refusal ("The trip has moved…"),
 *  and the offline line for no signal. */
export function tripErrorMessage(error: unknown, fallback: string): string {
  return classifyError(error) === 'offline' ? TRIP_OFFLINE : describeError(error, fallback)
}

/** The trips that belong on a film's page: its own address, or a showing on the page, so a trip
 *  proposed on a listing still shows once a morning links the film. */
export function tripsForFilm(trips: CinemaTrip[], key: string, showingIds: ReadonlySet<string>): CinemaTrip[] {
  return trips.filter((trip) => trip.filmKey === key || (trip.showing.showingId !== null && showingIds.has(trip.showing.showingId)))
}

export interface TripDay { day: string; cinemas: { venue: ProgrammeVenue; showings: ProgrammeShowing[] }[] }

/** The film page's times that a trip can take: confirmed and still to start (#345 §2), by day
 *  then cinema in the order each first shows that day. Unconfirmed and started ones cannot be
 *  proposed, suggested or moved to. */
export function pickableTimes(detail: CinemaFilmDetail, now: number, exclude?: string | null): TripDay[] {
  const venues = new Map(detail.venues.map((venue) => [venue.id, venue]))
  const days = new Map<string, Map<string, { venue: ProgrammeVenue; showings: ProgrammeShowing[] }>>()
  for (const showing of detail.showings) {
    const venue = venues.get(showing.venueId)
    if (!venue || showing.id === exclude || showing.confirmation !== 'confirmed' || Date.parse(showing.startsAtUtc) <= now) continue
    const day = londonDate(Date.parse(showing.startsAtUtc))
    const cinemas = days.get(day) ?? new Map()
    const group = cinemas.get(venue.id) ?? { venue, showings: [] }
    group.showings.push(showing)
    cinemas.set(venue.id, group)
    days.set(day, cinemas)
  }
  return [...days.entries()].sort(([a], [b]) => a.localeCompare(b)).map(([day, cinemas]) => ({ day, cinemas: [...cinemas.values()] }))
}

/** An evening, when picking a time: from five o'clock on the cinema's own clock (AL1, #422). */
const EVENING_FROM = '17:00'

/** Past this many times on show, a day folds to one row a cinema. The largest release of December
 *  2026 had 97 times on one evening, at eight cinemas. */
export const FOLD_OVER = 20

export function countTimes(cinemas: TripDay['cinemas']): number {
  return cinemas.reduce((count, { showings }) => count + showings.length, 0)
}

/** A day's cinemas with their evening times only; a cinema with none is left out. */
export function eveningTimes(cinemas: TripDay['cinemas']): TripDay['cinemas'] {
  return cinemas
    .map(({ venue, showings }) => ({ venue, showings: showings.filter((showing) => formatLondonClock(showing.startsAtUtc) >= EVENING_FROM) }))
    .filter(({ showings }) => showings.length > 0)
}

/** Where the picker opens. A time being changed opens on its own day with its own cinema first, and
 *  on the whole day when the trip is a matinée, as the evening alone would hide the times near it. */
export interface TripTimesStart { day: string | null; venueId?: string | null; whole?: boolean }

export function aroundShowing(showing: Pick<CinemaTrip['showing'], 'startsAtUtc' | 'venueId'>): TripTimesStart {
  return {
    day: londonDate(Date.parse(showing.startsAtUtc)),
    venueId: showing.venueId,
    whole: formatLondonClock(showing.startsAtUtc) < EVENING_FROM,
  }
}

/** The time picked, in two parts: "Mon 28 Dec · 19:10", and the cinema. */
export function pickedTime(days: TripDay[], showingId: string | null): { when: string; venue: string } | null {
  for (const { day, cinemas } of days) {
    for (const { venue, showings } of cinemas) {
      const showing = showings.find((item) => item.id === showingId)
      if (showing) return { when: `${formatWeekdayDate(day)} · ${tripClock(showing.startsAtUtc, showing.formats)}`, venue: venue.name }
    }
  }
  return null
}
