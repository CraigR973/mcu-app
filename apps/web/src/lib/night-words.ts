import type { MovieNightCandidate, MovieNightMatch, MovieNightParticipant, MovieNightSession } from '@mcu/shared'

import { listNames } from './people'
import { formatWeekdayDate, londonDate } from './utils'

/**
 * What a movie night says about itself — AL2 (#422). One set of words on every screen: a movie
 * night (not a screening or a session), pick, add a film.
 */

const HOUR = 3_600_000

/** When it is, or was: its planned time, or when it was started. */
function nightAt(night: MovieNightSession): number {
  return Date.parse(night.plannedStart ?? night.createdAt)
}

/** Tonight is today's, or one that began in the last 12 hours: a night runs past midnight. */
function isTonight(night: MovieNightSession, now: number): boolean {
  const at = nightAt(night)
  return londonDate(at) === londonDate(now) || (at <= now && now - at < 12 * HOUR)
}

/** Everyone but the reader, in the order they joined. */
export function othersIn(night: MovieNightSession, you: string | undefined): MovieNightParticipant[] {
  return night.people.filter((person) => person.id !== you)
}

/** "Tonight with Mark and Sam"; "Sat 26 Dec with Mark"; "Tonight, just you so far". */
export function nightTitle(night: MovieNightSession, you: string | undefined, now = Date.now()): string {
  const day = londonDate(nightAt(night))
  const year = day.slice(0, 4)
  const when = isTonight(night, now) ? 'Tonight' : `${formatWeekdayDate(day)}${year === londonDate(now).slice(0, 4) ? '' : ` ${year}`}`
  const others = othersIn(night, you)
  return others.length > 0 ? `${when} with ${listNames(others.map((person) => person.displayName))}` : `${when}, just you so far`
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

/** "You and Mark both picked"; "You, Mark and Sam all picked". */
export function whoPicked(night: MovieNightSession, you: string | undefined): string {
  const others = othersIn(night, you).map((person) => person.displayName)
  return `${listNames(['You', ...others])} ${others.length > 1 ? 'all' : 'both'} picked`
}

/** The row of a film, for the page to bring into view once it has been added. */
export const filmRowId = (suggestionId: string) => `film-${suggestionId}`

/** Which film a match is about, so one that was set aside is told from a new one. */
export function matchKey(match: MovieNightMatch): string {
  return match.movieId ?? `${match.title}|${String(match.year ?? '')}`
}
