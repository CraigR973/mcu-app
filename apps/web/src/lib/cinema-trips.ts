import type { CinemaFilmDetail, CinemaTrip, CinemaTripTicket, NeedsYouTripItem, NextScreening, NextTrip, TripPerson, TripReply, TripShowingFlag } from '@mcu/shared'

import { shiftDate, showingFormats, type ProgrammeShowing, type ProgrammeVenue } from './cinemas'
import { describeError, classifyError } from './describe-error'
import { shareLink } from './share'
import { notToldLine, untold } from './told'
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
  return notToldLine(trip.invitees)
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

/** Home's top slot: "Next cinema trip: Wild Horse Nine, Mon 9 Nov 20:10 at ODEON Glasgow Quay,
 *  with Mark". Since AR1 (#449) it names the cinema, as the slot is no longer every trip's. */
export function nextTripWords(trip: NextTrip): { detail: string; sentence: string } {
  const company = trip.withNames.length ? `, with ${trip.withNames.join(' and ')}` : ''
  const detail = `${tripWhen(trip.startsAtUtc)} at ${trip.venueName}${company}`
  return { detail, sentence: `Next cinema trip: ${trip.filmTitle}, ${detail}` }
}

/** The next trip is sooner than the next planned screening. */
export function tripIsSooner(trip: NextTrip | null, screening: NextScreening | null): trip is NextTrip {
  return trip !== null && (screening === null || Date.parse(trip.startsAtUtc) < Date.parse(screening.plannedStart))
}

/** The trip is today or tomorrow, by London dates. */
export function tripIsClose(trip: Pick<NextTrip, 'startsAtUtc'>, now: number = Date.now()): boolean {
  const day = londonDate(Date.parse(trip.startsAtUtc))
  const today = londonDate(now)
  return day === today || day === shiftDate(today, 1)
}

/**
 * AR1 (#449): Home is the collection first, so the next trip takes its top slot only on the day
 * before and on the day itself, and only when it is sooner than the next screening (#345).
 * Otherwise it is a line at the head of Home's "At the cinema".
 */
export function tripOnTop(trip: NextTrip | null, screening: NextScreening | null, now: number = Date.now()): trip is NextTrip {
  return tripIsSooner(trip, screening) && tripIsClose(trip, now)
}

/** Home's "At the cinema" line: "Wild Horse Nine · Mon 9 Nov 20:10 · ODEON Glasgow Quay". */
export function tripStripLine(trip: NextTrip): string {
  return `${trip.filmTitle} · ${tripWhen(trip.startsAtUtc)} · ${trip.venueName}`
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

// ---------------------------------------------------------------------------
// AN1 (#430): tickets booked. The app takes people's word for it: the cinema says nothing back.
// ---------------------------------------------------------------------------

/** Everyone going: the organiser, who always is, then each invitee whose reply is Going. */
export function goingPeople(trip: Pick<CinemaTrip, 'proposer' | 'invitees'>): TripPerson[] {
  return [trip.proposer, ...trip.invitees.filter((person) => person.reply === 'going')]
}

/** The tickets for the trip's time now, by whose they are. */
export function currentTickets(trip: Pick<CinemaTrip, 'tickets'>): Map<string, CinemaTripTicket> {
  return new Map(trip.tickets.filter((ticket) => ticket.current).map((ticket) => [ticket.profileId, ticket]))
}

/** Whether everyone going has said they have a ticket for the trip's time. */
export function everyoneHasTicket(trip: Pick<CinemaTrip, 'proposer' | 'invitees' | 'tickets'>): boolean {
  const have = currentTickets(trip)
  return goingPeople(trip).every((person) => have.has(person.profileId))
}

function joinNames(names: string[]): string {
  return names.length <= 1 ? (names[0] ?? '') : `${names.slice(0, -1).join(', ')} and ${names[names.length - 1] ?? ''}`
}

/** "Tickets: Craig booked for everyone", or person by person, "Mark has a ticket · Sam: not yet". */
export function ticketsLine(trip: Pick<CinemaTrip, 'proposer' | 'invitees' | 'tickets'>): string {
  const going = goingPeople(trip)
  const have = currentTickets(trip)
  if (![...have.keys()].length) return 'Tickets: not booked yet'
  const tickets = going.map((person) => have.get(person.profileId))
  const [first] = tickets
  if (first && first.forEveryone && tickets.every((ticket) => ticket?.answerId === first.answerId)) {
    return `Tickets: ${first.saidByYou ? 'you' : (first.saidByName ?? 'somebody')} booked for everyone`
  }
  const holders = [...going, ...[...have.values()].filter((ticket) => !going.some((person) => person.profileId === ticket.profileId))]
  const parts = holders.map((person) => {
    const has = have.has(person.profileId)
    if (person.isYou) return has ? 'You have a ticket' : 'You: not yet'
    return has ? `${person.displayName} has a ticket` : `${person.displayName}: not yet`
  })
  return `Tickets: ${parts.join(' · ')}`
}

/** A card's few words: "Tickets booked", "Tickets not booked yet", or how many of how many. */
export function ticketsStatus(booked: number, going: number): string {
  if (booked >= going) return 'Tickets booked'
  if (booked === 0) return 'Tickets not booked yet'
  return `Tickets booked for ${String(booked)} of ${String(going)}`
}

export function tripTicketsStatus(trip: Pick<CinemaTrip, 'proposer' | 'invitees' | 'tickets'>): string {
  const have = currentTickets(trip)
  const going = goingPeople(trip)
  return ticketsStatus(going.filter((person) => have.has(person.profileId)).length, going.length)
}

/** "Craig has booked tickets", "You and Mark have booked tickets": whoever said so for the time
 *  now. Null when nobody has. */
export function ticketsBookedBy(trip: Pick<CinemaTrip, 'tickets'>): string | null {
  const sayers = new Map<string, { name: string; you: boolean }>()
  for (const ticket of trip.tickets) {
    if (!ticket.current || ticket.saidById === null) continue
    sayers.set(ticket.saidById, { name: ticket.saidByYou ? 'You' : (ticket.saidByName ?? 'Somebody'), you: ticket.saidByYou })
  }
  if (!sayers.size) return null
  const people = [...sayers.values()].sort((a, b) => Number(b.you) - Number(a.you))
  const names = people.map((person, index) => (index > 0 && person.you ? 'you' : person.name))
  const single = people.length === 1 && !people[0]?.you
  return `${joinNames(names)} ${single ? 'has' : 'have'} booked tickets`
}

/** What moving the trip says first: "Craig has booked tickets for 19:10. Moving the trip does
 *  not change them." */
export function moveTicketsWarning(trip: Pick<CinemaTrip, 'tickets' | 'showing'>): string | null {
  const by = ticketsBookedBy(trip)
  return by ? `${by} for ${formatLondonClock(trip.showing.startsAtUtc)}. Moving the trip does not change them.` : null
}

/** What calling the trip off says too: "Craig has booked tickets. Cancelling the trip does not
 *  cancel them." */
export function cancelTicketsWarning(trip: Pick<CinemaTrip, 'tickets'>): string | null {
  const by = ticketsBookedBy(trip)
  return by ? `${by}. Cancelling the trip does not cancel them.` : null
}

/** One answer's tickets, as a line: who has them, and whether the reader gave it. */
export interface TicketAnswer { answerId: string; current: boolean; saidByYou: boolean; forEveryone: boolean; holders: CinemaTripTicket[] }

export function ticketAnswers(trip: Pick<CinemaTrip, 'tickets'>): TicketAnswer[] {
  const answers = new Map<string, TicketAnswer>()
  for (const ticket of trip.tickets) {
    const answer = answers.get(ticket.answerId) ?? { answerId: ticket.answerId, current: ticket.current, saidByYou: ticket.saidByYou, forEveryone: ticket.forEveryone, holders: [] }
    answer.holders.push(ticket)
    answers.set(ticket.answerId, answer)
  }
  return [...answers.values()]
}

/** A ticket for a time the trip has been moved from: "Craig and Mark have tickets for the old
 *  time, Mon 9 Nov 19:00 at ODEON Glasgow Quay". */
export function oldTicketsLine(answer: TicketAnswer): string {
  const names = answer.holders.map((ticket) => (ticket.isYou ? 'You' : ticket.displayName))
  const youFirst = names.includes('You') ? ['You', ...names.filter((name) => name !== 'You')] : names
  const words = youFirst.map((name, index) => (index > 0 && name === 'You' ? 'you' : name))
  const [first] = answer.holders
  const when = first ? `${tripWhen(first.startsAtUtc)} at ${first.venueName}` : ''
  const have = words.length > 1 ? 'have tickets' : words[0] === 'You' ? 'have a ticket' : 'has a ticket'
  return `${joinNames(words)} ${have} for the old time, ${when}`
}

/** What Undo takes back, for a screen reader: "Undo: booked for everyone" or "Undo: your ticket". */
export function undoLabel(answer: TicketAnswer): string {
  return answer.forEveryone ? 'Undo: booked for everyone' : 'Undo: your ticket'
}

/** Whether the reader can say they have booked: they are going, the showing is still to come, and
 *  not everyone going has a ticket. Which of the two answers would write anything. */
export function ticketChoices(trip: Pick<CinemaTrip, 'proposer' | 'invitees' | 'tickets'>): { forEveryone: boolean; justMine: boolean } | null {
  const going = goingPeople(trip)
  const me = going.find((person) => person.isYou)
  if (!me || everyoneHasTicket(trip)) return null
  return { forEveryone: true, justMine: !currentTickets(trip).has(me.profileId) }
}
