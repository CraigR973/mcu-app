import type { MovieNightSession } from '@mcu/shared/movie-night'

import { askedFor, hasFinished, wasCalledOff } from './night-stage'
import { filmOf, nightDay, nightTitle, othersIn } from './night-words'
import { listNames } from './people'
import { notToldLine } from './told'
import { formatDayMonth, formatLondonClock, formatShortDate, londonDate } from './utils'

/**
 * Movie nights as rows on their tab — AL5 (#422). What is coming up leads, by the film once there
 * is one and by who wants one until then; past nights are named by their film, as a date and names
 * said nothing of what was watched.
 */
export interface NightRow {
  /** The film settled on, or agreed on; null until there is one. */
  film: { title: string; posterPath: string | null } | null
  title: string
  line: string
  /** What wants looking at: somebody who has not been told, or a question still open. */
  warning?: string | null
  asks?: string
}

/** When it is for: its planned time, or when it was started. */
export function nightTime(night: MovieNightSession): number {
  return Date.parse(night.plannedStart ?? night.createdAt)
}

/** Ended, or planned for a day already gone (AC4). An open night with no planned day, or planned
 *  for today or later, is still to come. */
export function isPast(night: MovieNightSession, today: string): boolean {
  return night.status === 'ended' || (night.plannedStart !== null && londonDate(Date.parse(night.plannedStart)) < today)
}

/** Open nights: tonight's first, then the soonest planned, then any left open from before. */
export function comingUp(nights: MovieNightSession[], now = Date.now()): MovieNightSession[] {
  const today = londonDate(now)
  const place = (night: MovieNightSession) => (nightDay(night, now) === 'Tonight' ? 0 : night.plannedStart ? 1 : 2)
  return nights.filter((night) => !isPast(night, today)).sort((a, b) =>
    place(a) - place(b) || (place(a) === 2 ? nightTime(b) - nightTime(a) : nightTime(a) - nightTime(b)))
}

/** Past nights, the latest first: those that came to a film, then those that did not. */
export function pastNights(nights: MovieNightSession[], now = Date.now()): { withFilm: MovieNightSession[]; without: MovieNightSession[] } {
  const past = nights.filter((night) => isPast(night, londonDate(now))).sort((a, b) => nightTime(b) - nightTime(a))
  return { withFilm: past.filter((night) => filmOf(night) !== null), without: past.filter((night) => filmOf(night) === null) }
}

/** How far an open night has got, to the person reading it. */
function progress(night: MovieNightSession, you: string | undefined): string {
  const me = night.people.find((person) => person.id === you)
  if (me?.cantMakeIt) return 'You said you can’t make it'
  if (me && !(me.isIn ?? true)) return 'You haven’t opened it yet'
  if (night.match) return `It’s a match: ${night.match.title}`
  if (hasFinished(me)) {
    const waiting = othersIn(night, you).some((person) => (person.isIn ?? true) && !hasFinished(person))
    return waiting ? 'You’re done, waiting for the others' : 'No match yet'
  }
  const picks = me?.added ?? 0
  return picks > 0 ? `You’ve picked ${String(picks)}` : 'Nothing picked yet'
}

export function openRow(night: MovieNightSession, you: string | undefined, now = Date.now()): NightRow {
  const me = night.people.find((person) => person.id === you)
  const others = othersIn(night, you).filter((person) => !person.cantMakeIt)
  const clock = night.plannedStart ? formatLondonClock(night.plannedStart) : null
  const warning = me?.cantMakeIt ? null : notToldLine(others)
  if (night.settled) {
    const day = [nightDay(night, now), clock].filter(Boolean).join(', ')
    const company = others.length > 0 ? `with ${listNames(others.map((person) => person.displayName))}` : 'just you so far'
    return { film: night.settled.film, title: night.settled.film.title, line: `${day} · ${me?.cantMakeIt ? 'you can’t make it' : company}`, warning }
  }
  const unopened = me && !(me.isIn ?? true) && !me.cantMakeIt
  return {
    film: night.match,
    title: (unopened ? askedFor(night, you, now) : null) ?? nightTitle(night, you, now),
    line: [clock, progress(night, you)].filter(Boolean).join(' · '),
    warning,
  }
}

/** "11 Oct, with Mark", and whether there is still something to say of it. */
export function pastRow(night: MovieNightSession, you: string | undefined, now = Date.now()): NightRow {
  const film = filmOf(night)
  const me = night.people.find((person) => person.id === you)
  const day = night.watched?.day ?? londonDate(nightTime(night))
  const date = day.slice(0, 4) === londonDate(now).slice(0, 4) ? formatDayMonth(day) : formatShortDate(day)
  const others = othersIn(night, you).filter((person) => person.isIn ?? true).map((person) => person.displayName)
  const company = me && !(me.isIn ?? true) ? ' · without you' : others.length > 0 ? `, with ${listNames(others)}` : ', just you'
  const became = wasCalledOff(night) ? ' · called off' : night.watched?.you === false ? ' · not watched' : ''
  return {
    film,
    title: film?.title ?? nightTitle(night, you, now),
    line: film ? `${date}${company}${became}` : wasCalledOff(night) ? 'Called off' : 'No film settled on',
    asks: night.watched?.asked ? 'Did you watch it?' : undefined,
  }
}
