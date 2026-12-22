import { useState } from 'react'
import type { CinemaTrip, DidYouWatch, TripDidYouWatch } from '@mcu/shared'
import type { MovieNightSession, MovieNightWatched } from '@mcu/shared/movie-night'

import { goingPeople } from './cinema-trips'
import { dayName, filmOf, othersIn } from './night-words'
import { listNames } from './people'
import { formatLondonClock, londonDate } from './utils'

/**
 * "Did you watch it?", the morning after a settled night — AL5 (#422): the question, what each
 * answer is called and what was said, in one place for Home, Needs you and the night's own page.
 * Since AN2 (#430) the morning after a cinema trip too, in the same words, and on the trip's page.
 */

/** A night's question, or a trip's: a trip's has its `tripId` where a night's has its `sessionId`. */
export type WatchAsk = Omit<DidYouWatch, 'sessionId'> & { sessionId?: string; tripId?: string }

/** Which night or trip a question is of, for a list: a night's id as it always was, a trip's marked. */
export function watchKey(ask: WatchAsk): string {
  return ask.tripId ? `trip:${ask.tripId}` : ask.sessionId ?? ''
}

const DAY = 86_400_000

/** "last night"; "yesterday", for one planned for the daytime; "on Fri 18 Dec". */
export function whenItWas(day: string, plannedStart: string | null, now = Date.now()): string {
  const yesterday = new Date(Date.parse(londonDate(now)) - DAY).toISOString().slice(0, 10)
  if (day !== yesterday) return `on ${dayName(day, now)}`
  const at = plannedStart ? formatLondonClock(plannedStart) : ''
  return at >= '06:00' && at < '17:00' ? 'yesterday' : 'last night'
}

/** Whether a question is which of a night's films it was (AO1, #434): a night nobody settled, with
 *  more than one film it could have been. */
export function severalFilms(ask: Pick<WatchAsk, 'choices'>): boolean {
  return ask.choices.length > 1
}

/** The question, and what to tap. "Us both" and "us all" are everyone who was in. Once somebody has
 *  answered for themselves alone, so does each of the others. Of a night nobody settled with
 *  several films it could have been, which one (AO1, #434). */
export function questionWords(ask: WatchAsk, now = Date.now()): { title: string; detail: string; yes: string; no: string } {
  const when = whenItWas(ask.day, ask.plannedStart, now)
  const seen = ask.watchedNames
  const several = severalFilms(ask)
  return {
    title: several
      ? `Did you watch one of these ${when}?`
      : seen.length > 0 ? `${listNames(seen)} watched ${ask.title} ${when}. Did you?` : `Did you watch ${ask.title} ${when}?`,
    detail: several || seen.length < ask.withNames.length ? `With ${listNames(ask.withNames)}` : '',
    yes: ask.justYou ? 'Yes, log it' : `Yes, log it for us ${ask.withNames.length > 1 ? 'all' : 'both'}`,
    no: several ? 'None of these' : ask.justYou ? 'I didn’t' : 'We didn’t',
  }
}

/** "Logged for you and Mark"; "Logged in your diary", when nobody else has it. */
export function loggedWords(watched: MovieNightWatched, you: string | undefined): string {
  const others = watched.by.filter((person) => person.id !== you).map((person) => person.displayName)
  return others.length > 0 ? `Logged for ${listNames(['you', ...others])}` : 'Logged in your diary'
}

/** A trip's: "You and Mark saw it"; "You saw it". */
export function sawWords(watched: MovieNightWatched, you: string | undefined): string {
  const others = watched.by.filter((person) => person.id !== you).map((person) => person.displayName)
  return `${listNames(['You', ...others])} saw it`
}

/** Whether it is still to be answered, given what the night last said of it. */
export function stillAsking(said: MovieNightWatched | null | undefined): boolean {
  return said?.asked ?? true
}

/** The question as a night's own page has it, for the same words as Home's. */
export function questionOn(night: MovieNightSession, you: string | undefined): DidYouWatch | null {
  const watched = night.watched ?? null
  const choices = watched?.choices ?? []
  // A night nobody settled asks which of its films it was (AO1, #434); one settled, about its film.
  const film = choices.length > 0
    ? { movieId: choices.length === 1 ? choices[0].movieId : null, title: choices.map((choice) => choice.title).join(' or '), posterPath: choices[0].posterPath }
    : filmOf(night)
  if (!film || !watched) return null
  const others = othersIn(night, you).filter((person) => person.isIn ?? true)
  const seen = new Set(watched.by.map((person) => person.id))
  return {
    sessionId: night.id,
    choices,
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

/** The question as a trip's own page has it, for the same words as Home's (AN2, #430). */
export function questionOnTrip(trip: CinemaTrip): ShownWatch | null {
  const said = trip.watched
  if (!said) return null
  const others = goingPeople(trip).filter((person) => !person.isYou)
  const seen = new Set(said.by.map((person) => person.id))
  return {
    tripId: trip.id,
    choices: [],
    movieId: null,
    title: trip.filmTitle,
    posterPath: trip.posterPath,
    day: said.day,
    plannedStart: trip.showing.startsAtUtc,
    withNames: others.map((person) => person.displayName),
    watchedNames: others.filter((person) => seen.has(person.profileId)).map((person) => person.displayName),
    justYou: said.justYou,
    said,
  }
}

/** A question, with what the night or trip says of it once it has been answered, and whether that
 *  was here. */
export type ShownWatch = WatchAsk & { said?: MovieNightWatched; justNow?: boolean }

/**
 * The nights somebody is to say whether they watched, with any they have just answered. An answer
 * takes the question off Needs you at once, so each is kept here, in its place, with the stars and
 * the way to take it back, until they leave the page (as a night turned down is, AL4). Since AN2
 * (#430) the trips too, in the same list.
 */
export function useDidYouWatch(asked: DidYouWatch[] | undefined, you: string | undefined, trips?: TripDidYouWatch[]) {
  const [answered, setAnswered] = useState<ShownWatch[]>([])
  const kept = new Set(answered.map(watchKey))
  const watches: ShownWatch[] = [...answered, ...[...(asked ?? []), ...(trips ?? [])].filter((ask) => !kept.has(watchKey(ask)))]
    // As the API orders them: the latest first.
    .sort((a, b) => b.day.localeCompare(a.day) || watchKey(a).localeCompare(watchKey(b)))

  function keep(ask: ShownWatch | null) {
    if (ask?.said) setAnswered((now) => [...now.filter((one) => watchKey(one) !== watchKey(ask)), { ...ask, justNow: true }])
  }
  function onWatched(night: MovieNightSession) {
    const ask = questionOn(night, you)
    keep(ask && night.watched ? { ...ask, said: night.watched } : null)
  }
  const onTripWatched = (trip: CinemaTrip) => keep(questionOnTrip(trip))
  return { watches, onWatched, onTripWatched }
}
