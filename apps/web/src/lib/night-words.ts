import type { NightInProgress, NightInvite } from '@mcu/shared'
import type { MovieListFilm, MovieNightMatch, MovieNightParticipant, MovieNightSession } from '@mcu/shared/movie-night'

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

export function filmCount(count: number): string {
  return `${String(count)} film${count === 1 ? '' : 's'}`
}

/** On Home, a night you were asked to (AL3, #422): who asked, when, who else and how many films, or
 *  the film itself once one is settled on (AL4). */
export function inviteWords(invite: NightInvite, now = Date.now()): { title: string; detail: string } {
  const at = invite.plannedStart ? ` at ${formatLondonClock(invite.plannedStart)}` : ''
  const company = invite.withNames.length > 0 ? `, with ${listNames(invite.withNames)}` : ''
  const films = invite.settledOn ? ` The film is ${invite.settledOn}.` : invite.films > 0 ? ` ${filmCount(invite.films)} on the list.` : ''
  return {
    title: `${invite.fromName} asked you to a movie night`,
    detail: `${nightDay(invite, now)}${at}${company}.${films}`,
  }
}

/** Where a night in progress has got to: the film, or how many there are to choose from. */
function progressDetail(night: NightInProgress): string {
  if (night.state === 'settled' && night.matchTitle) return `The film is ${night.matchTitle}`
  return night.films === 0 ? 'Nothing on the list yet' : `${filmCount(night.films)} on the list`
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

export function runtimeText(minutes: number | null | undefined): string | null {
  return minutes ? `${String(Math.floor(minutes / 60))}h ${String(minutes % 60)}m` : null
}

/** "1973 · 2h 2m", or whichever of the two is known. */
export function yearAndRuntime(film: { year?: number | null; runtimeMinutes?: number | null }): string {
  return [film.year, runtimeText(film.runtimeMinutes)].filter(Boolean).join(' · ')
}

/** "Upvoted by you, Mark and Sam": the reader comes first in what the API sends. */
export function upvotedBy(film: Pick<MovieListFilm, 'upvotes' | 'mine'>): string {
  const names = film.upvotes.map((person, index) => (film.mine && index === 0 ? 'you' : person.displayName))
  return names.length > 0 ? `Upvoted by ${listNames(names)}` : ''
}
