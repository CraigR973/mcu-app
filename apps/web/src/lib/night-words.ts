import type { NightInProgress, NightInvite } from '@mcu/shared'
import type { MovieNightCandidate, MovieNightMatch, MovieNightParticipant, MovieNightSession } from '@mcu/shared/movie-night'

import { listNames } from './people'
import { formatLondonClock, formatWeekdayDate, londonDate } from './utils'

/**
 * What a movie night says about itself — AL2 (#422). One set of words on every screen: a movie
 * night (not a screening or a session), pick, add a film.
 */

const HOUR = 3_600_000

type NightTime = Pick<MovieNightSession, 'plannedStart' | 'createdAt'>

/** "Sat 26 Dec", with its year when that is not this one. */
export function dayName(day: string, now = Date.now()): string {
  const year = day.slice(0, 4)
  return `${formatWeekdayDate(day)}${year === londonDate(now).slice(0, 4) ? '' : ` ${year}`}`
}

/** "Tonight", or the day it is or was, by its planned time or when it was started: "Sat 26 Dec".
 *  Tonight is today's, or one that began in the last 12 hours: a night runs past midnight. */
export function nightDay(night: NightTime, now = Date.now()): string {
  const at = Date.parse(night.plannedStart ?? night.createdAt)
  const day = londonDate(at)
  return day === londonDate(now) || (at <= now && now - at < 12 * HOUR) ? 'Tonight' : dayName(day, now)
}

function withWhom(night: NightTime, others: string[], now: number): string {
  return others.length > 0 ? `${nightDay(night, now)} with ${listNames(others)}` : `${nightDay(night, now)}, just you so far`
}

/** Everyone but the reader, in the order they joined. */
export function othersIn(night: MovieNightSession, you: string | undefined): MovieNightParticipant[] {
  return night.people.filter((person) => person.id !== you)
}

/** The film a night came to: the one settled on, or else the last everyone agreed on. */
export function filmOf(night: MovieNightSession): MovieNightMatch | null {
  return night.settled?.film ?? night.match
}

/** "Tonight with Mark and Sam"; "Sat 26 Dec with Mark"; "Tonight, just you so far". Somebody who
 *  can't make it is not who it is with (AL4, #422). */
export function nightTitle(night: MovieNightSession, you: string | undefined, now = Date.now()): string {
  return withWhom(night, othersIn(night, you).filter((person) => !person.cantMakeIt).map((person) => person.displayName), now)
}

function filmCount(count: number): string {
  return `${String(count)} film${count === 1 ? '' : 's'}`
}

/** On Home, a night you were asked to (AL3, #422): who asked, when, who else and how many films, or
 *  the film itself once one is settled on (AL4). */
export function inviteWords(invite: NightInvite, now = Date.now()): { title: string; detail: string } {
  const at = invite.plannedStart ? ` at ${formatLondonClock(invite.plannedStart)}` : ''
  const company = invite.withNames.length > 0 ? `, with ${listNames(invite.withNames)}` : ''
  const films = invite.settledOn ? ` The film is ${invite.settledOn}.` : invite.films > 0 ? ` ${filmCount(invite.films)} to pick from.` : ''
  return {
    title: `${invite.fromName} asked you to a movie night`,
    detail: `${nightDay(invite, now)}${at}${company}.${films}`,
  }
}

/** Where a night in progress has got to: your own picks while you choose, then what they came to
 *  (AL4, #422). */
function progressDetail(night: NightInProgress): string {
  if (night.state === 'settled' && night.matchTitle) return `The film is ${night.matchTitle}`
  if (night.matchTitle) return `It’s a match: ${night.matchTitle}`
  if (night.state === 'closest') return 'No match yet. See what came closest'
  if (night.state === 'done') return `${night.yourPicks > 0 ? `You picked ${String(night.yourPicks)}` : 'You’re done'} · waiting for the others`
  if (night.films === 0) return 'No films yet'
  return `${filmCount(night.films)} · ${night.yourPicks > 0 ? `you’ve picked ${String(night.yourPicks)}` : 'nothing picked yet'}`
}

/** On Home, a night in progress (AL3): when and who with, and how far it has got. */
export function progressWords(night: NightInProgress, now = Date.now()): { title: string; detail: string } {
  return { title: withWhom(night, night.withNames, now), detail: progressDetail(night) }
}

/** On Home, once you have said you can't make a night you were asked to (AL4, #422). What the app
 *  can promise is that whoever asked will see it: a push may not reach them tonight. */
export function turnedDownWords(invite: NightInvite, now = Date.now()): string {
  const day = nightDay(invite, now)
  return `${invite.fromName} can see you can’t make it ${day === 'Tonight' ? 'tonight' : `on ${day}`}.`
}

const NUMBERS = ['None', 'One', 'Two', 'Three', 'Four', 'Five', 'Six', 'Seven', 'Eight', 'Nine', 'Ten']

/** "Ten from the shelf, under two hours"; "Four horror films from the shelf, in 4K". */
function dealtWords(count: number, filters: Record<string, unknown>): string {
  const genre = typeof filters.genre === 'string' ? (filters.genre === 'TV Movie' ? 'TV' : filters.genre.toLowerCase()) : ''
  const films = genre ? ` ${genre} film${count === 1 ? '' : 's'}` : ''
  const narrowed = [
    filters.underTwoHours === true && 'under two hours',
    filters.fourK === true && 'in 4K',
    filters.inNeitherDiary === true && 'in nobody’s diary',
  ].filter(Boolean)
  return [`${NUMBERS[count] ?? String(count)}${films} from the shelf`, ...narrowed].join(', ')
}

/** The one line of what to do: where the films came from, then how a night works. */
export function whatToDo(night: MovieNightSession, cards: MovieNightCandidate[]): string {
  const dealt = cards.filter((card) => card.suggestedBy === null).length
  return [
    dealt > 0 ? dealtWords(dealt, night.filters) : null,
    'Pick every one you’d happily watch',
    'Picks stay private until you match',
  ].filter(Boolean).map((sentence) => `${String(sentence)}.`).join(' ')
}

/**
 * How far somebody has got — AE10 (#355). A count, never the films: picks stay hidden until a
 * match (#157). Read defensively, as a night cached before AE10 carries none of it.
 */
export function pickedLine(person: MovieNightParticipant, isYou: boolean, ended: boolean): string {
  if (person.cantMakeIt) return ended ? 'Couldn’t make it' : 'Can’t make it'
  const count = person.added ?? 0
  if (count > 0) return `${String(count)} picked`
  if (isYou || (person.lastSeen ?? null) !== null) return ended ? 'No picks' : 'No picks yet'
  return ended ? 'Never opened it' : 'Not opened yet'
}

export function runtimeText(minutes: number | null | undefined): string | null {
  return minutes ? `${String(Math.floor(minutes / 60))}h ${String(minutes % 60)}m` : null
}

/** "1973 · 2h 2m", or whichever of the two is known. */
export function yearAndRuntime(film: { year?: number | null; runtimeMinutes?: number | null }): string {
  return [film.year, runtimeText(film.runtimeMinutes)].filter(Boolean).join(' · ')
}

/**
 * Why a film is on the list: whose idea it is (AL2), or why the night dealt it (AE10, #355).
 * "In nobody’s diary" is what the app knows, not "unseen".
 */
export function whyHere(card: MovieNightCandidate, you: string | undefined): string {
  if (card.suggestedBy) {
    const idea = card.suggestedById && card.suggestedById === you ? 'Your idea' : `${card.suggestedBy}’s idea`
    if (card.movieId) return idea
    return `${idea} · ${card.streamingOn.length > 0 ? `on ${card.streamingOn.join(', ')}` : 'not on the shelf'}`
  }
  const people = card.people ?? []
  if (card.dealtAs === 'worthARewatch') {
    const fans = people.filter((person) => person.personalRating !== null && person.personalRating >= 4.5)
    return fans.length > 0
      ? `Worth a rewatch · ${fans.map((person) => `${person.personName} ${String(person.personalRating)}/5`).join(', ')}`
      : 'Worth a rewatch'
  }
  if (card.dealtAs === 'inNeitherDiary') return people.length > 1 ? 'In nobody’s diary' : 'Not in your diary'
  return 'From the shelf'
}

/** "You and Mark both picked"; "You, Mark and Sam all picked": everyone who is in, which is what a
 *  match is (AL4, #422). Read afterwards by somebody who was not, it is the others alone. */
export function whoPicked(night: MovieNightSession, you: string | undefined): string {
  const others = othersIn(night, you).filter((person) => person.isIn ?? true).map((person) => person.displayName)
  const names = [...(night.people.some((person) => person.id === you && !(person.isIn ?? true)) ? [] : ['You']), ...others]
  return `${listNames(names)} ${names.length > 2 ? 'all' : 'both'} picked`
}

/** The row of a film, for the page to bring into view once it has been added. */
export const filmRowId = (suggestionId: string) => `film-${suggestionId}`

/** Which film a match is about, so one that was set aside is told from a new one: its card, or
 *  what there is in an answer from before AL4. */
export function matchKey(match: MovieNightMatch): string {
  return match.suggestionId ?? match.movieId ?? `${match.title}|${String(match.year ?? '')}`
}
