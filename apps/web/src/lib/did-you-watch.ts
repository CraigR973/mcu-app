import { useState } from 'react'
import type { DidYouWatch } from '@mcu/shared'
import type { MovieNightSession, MovieNightWatched } from '@mcu/shared/movie-night'

import { dayName, filmOf, othersIn } from './night-words'
import { listNames } from './people'
import { formatLondonClock, londonDate } from './utils'

/**
 * "Did you watch it?", the morning after a settled night — AL5 (#422): the question, what each
 * answer is called and what was said, in one place for Home, Needs you and the night's own page.
 */

const DAY = 86_400_000

/** "last night"; "yesterday", for one planned for the daytime; "on Fri 18 Dec". */
export function whenItWas(day: string, plannedStart: string | null, now = Date.now()): string {
  const yesterday = new Date(Date.parse(londonDate(now)) - DAY).toISOString().slice(0, 10)
  if (day !== yesterday) return `on ${dayName(day, now)}`
  const at = plannedStart ? formatLondonClock(plannedStart) : ''
  return at >= '06:00' && at < '17:00' ? 'yesterday' : 'last night'
}

/** The question, and what to tap. "Us both" and "us all" are everyone who was in. Once somebody has
 *  answered for themselves alone, so does each of the others. */
export function questionWords(ask: DidYouWatch, now = Date.now()): { title: string; detail: string; yes: string; no: string } {
  const when = whenItWas(ask.day, ask.plannedStart, now)
  const seen = ask.watchedNames
  return {
    title: seen.length > 0 ? `${listNames(seen)} watched ${ask.title} ${when}. Did you?` : `Did you watch ${ask.title} ${when}?`,
    detail: seen.length < ask.withNames.length ? `With ${listNames(ask.withNames)}` : '',
    yes: ask.justYou ? 'Yes, log it' : `Yes, log it for us ${ask.withNames.length > 1 ? 'all' : 'both'}`,
    no: ask.justYou ? 'I didn’t' : 'We didn’t',
  }
}

/** "Logged for you and Mark"; "Logged in your diary", when nobody else has it. */
export function loggedWords(watched: MovieNightWatched, you: string | undefined): string {
  const others = watched.by.filter((person) => person.id !== you).map((person) => person.displayName)
  return others.length > 0 ? `Logged for ${listNames(['you', ...others])}` : 'Logged in your diary'
}

/** Whether it is still to be answered, given what the night last said of it. */
export function stillAsking(said: MovieNightWatched | null | undefined): boolean {
  return said?.asked ?? true
}

/** The question as a night's own page has it, for the same words as Home's. */
export function questionOn(night: MovieNightSession, you: string | undefined): DidYouWatch | null {
  const film = filmOf(night)
  const watched = night.watched ?? null
  if (!film || !watched) return null
  const others = othersIn(night, you).filter((person) => person.isIn ?? true)
  const seen = new Set(watched.by.map((person) => person.id))
  return {
    sessionId: night.id,
    movieId: film.movieId,
    title: film.title,
    posterPath: film.posterPath,
    day: watched.day,
    plannedStart: night.plannedStart,
    withNames: others.map((person) => person.displayName),
    watchedNames: others.filter((person) => seen.has(person.id)).map((person) => person.displayName),
    justYou: watched.justYou,
  }
}

/** A question, with what the night says of it once it has been answered, and whether that was here. */
export type ShownWatch = DidYouWatch & { said?: MovieNightWatched; justNow?: boolean }

/**
 * The nights somebody is to say whether they watched, with any they have just answered. An answer
 * takes the question off Needs you at once, so each is kept here, in its place, with the stars and
 * the way to take it back, until they leave the page (as a night turned down is, AL4).
 */
export function useDidYouWatch(asked: DidYouWatch[] | undefined, you: string | undefined) {
  const [answered, setAnswered] = useState<ShownWatch[]>([])
  const kept = new Set(answered.map((one) => one.sessionId))
  const watches: ShownWatch[] = [...answered, ...(asked ?? []).filter((ask) => !kept.has(ask.sessionId))]
    // As the API orders them: the latest evening first.
    .sort((a, b) => b.day.localeCompare(a.day) || a.sessionId.localeCompare(b.sessionId))

  function onWatched(night: MovieNightSession) {
    const ask = questionOn(night, you)
    const said = night.watched
    if (ask && said) setAnswered((now) => [...now.filter((one) => one.sessionId !== night.id), { ...ask, said, justNow: true }])
  }
  return { watches, onWatched }
}
