import type { MovieNightSession } from '@mcu/shared/movie-night'

import { askedFor, wasCalledOff } from './night-stage'
import { filmOf, nightDay, nightTitle, othersIn } from './night-words'
import { listNames } from './people'
import { closesAt } from './planned-time'
import { notToldLine } from './told'
import { formatDayMonth, formatLondonClock, formatShortDate, londonDate } from './utils'

/**
 * Movie nights as rows on their tab — AL5 (#422). What is coming up leads, by the film once there
 * is one and by who wants one until then; past nights are named by their film, as a date and names
 * said nothing of what was watched.
 */
export interface NightRow {
  /** The film chosen; null until there is one. */
  film: { title: string; posterPath: string | null } | null
  title: string
  line: string
  /** What wants looking at: somebody who has not been told, or a question still open. */
  warning?: string | null
}

/** When it is for: its planned time, or when it was started. */
export function nightTime(night: MovieNightSession): number {
  return Date.parse(night.plannedStart ?? night.createdAt)
}

/** Ended, or planned and past six the morning after, when it closes by itself: at half past
 *  midnight last evening's night is still on (AV2, #479). An open night with no planned day is
 *  still to come: the API closes those as it reads them. */
export function isPast(night: MovieNightSession, now = Date.now()): boolean {
  return night.status === 'ended' || (night.plannedStart !== null && closesAt(night) <= now)
}

/** Open nights: tonight's first, then the soonest planned, then any left open from before. */
export function comingUp(nights: MovieNightSession[], now = Date.now()): MovieNightSession[] {
  const place = (night: MovieNightSession) => (nightDay(night, now) === 'Tonight' ? 0 : night.plannedStart ? 1 : 2)
  return nights.filter((night) => !isPast(night, now)).sort((a, b) =>
    place(a) - place(b) || (place(a) === 2 ? nightTime(b) - nightTime(a) : nightTime(a) - nightTime(b)))
}

/** Past nights, the latest first: those that came to a film, then those that did not. */
export function pastNights(nights: MovieNightSession[], now = Date.now()): { withFilm: MovieNightSession[]; without: MovieNightSession[] } {
  const past = nights.filter((night) => isPast(night, now)).sort((a, b) => nightTime(b) - nightTime(a))
  return { withFilm: past.filter((night) => filmOf(night) !== null), without: past.filter((night) => filmOf(night) === null) }
}

/** How far an open night has got, to the person reading it. */
function progress(night: MovieNightSession, you: string | undefined): string {
  const me = night.people.find((person) => person.id === you)
  return me?.cantMakeIt ? 'You said you can’t make it' : 'No film chosen yet'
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
  const unopened = me && me.lastSeen === null && !me.cantMakeIt
  return {
    film: night.match,
    title: (unopened ? askedFor(night, you, now) : null) ?? nightTitle(night, you, now),
    line: [clock, progress(night, you)].filter(Boolean).join(' · '),
    warning,
  }
}

/** "11 Oct, with Mark" */
export function pastRow(night: MovieNightSession, you: string | undefined, now = Date.now()): NightRow {
  const film = filmOf(night)
  const me = night.people.find((person) => person.id === you)
  const day = londonDate(nightTime(night))
  const date = day.slice(0, 4) === londonDate(now).slice(0, 4) ? formatDayMonth(day) : formatShortDate(day)
  const others = othersIn(night, you).filter((person) => !person.cantMakeIt).map((person) => person.displayName)
  const company = me?.cantMakeIt ? ' · without you' : others.length > 0 ? `, with ${listNames(others)}` : ', just you'
  const became = wasCalledOff(night) ? ' · called off' : ''
  return {
    film,
    title: film?.title ?? nightTitle(night, you, now),
    line: film ? `${date}${company}${became}` : wasCalledOff(night) ? 'Called off' : 'No film settled on',
  }
}
