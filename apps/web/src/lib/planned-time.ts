import type { MovieNightSession } from '@mcu/shared/movie-night'

import { dayName } from './night-words'
import { formatLondonClock, londonDate } from './utils'

const londonHour = (at: number) => Number(formatLondonClock(new Date(at).toISOString()).slice(0, 2))

/** The first six in the morning, in London, after a time: a night runs past midnight, so that is
 *  when it is over. The API closes nights by the same rule (`services/movie_night/closing.py`). */
export function morningAfter(at: number): number {
  const day = new Date(`${londonDate(at)}T06:00:00Z`)
  if (londonHour(at) >= 6) day.setUTCDate(day.getUTCDate() + 1)
  // Six in London is five in UTC while the clocks are forward.
  return day.getTime() - (londonHour(day.getTime()) - 6) * 3_600_000
}

/** When a night closes by itself: the morning after its date, or after its film was settled on. */
export function closesAt(night: Pick<MovieNightSession, 'plannedStart' | 'createdAt' | 'settled'>): number {
  return morningAfter(Math.max(Date.parse(night.plannedStart ?? night.createdAt), night.settled ? Date.parse(night.settled.at) : 0))
}

/** Between midnight and six, when "tonight" is nearly over (AV2, #479). */
export function smallHours(now = Date.now()): boolean {
  return londonHour(now) < 6
}

export function closesThisMorning(night: Parameters<typeof closesAt>[0], now = Date.now()): boolean {
  return smallHours(now) && closesAt(night) === morningAfter(now)
}

/** A night's time as a date and time field has it, and in words — AL5 (#422), for starting one and
 *  for moving one. The field is on the phone's own clock; the words are London's, as every other
 *  time in the app is. */

export function fieldTime(at: number): string {
  return new Date(at - new Date(at).getTimezoneOffset() * 60_000).toISOString().slice(0, 16)
}

/** Eight the next evening: where a night that is not tonight begins. Before six in the morning the
 *  next evening is that same day's, as tonight is still the one before (AV2, #479). */
export function tomorrowAtEight(now = Date.now()): string {
  const evening = new Date(now)
  if (evening.getHours() >= 6) evening.setDate(evening.getDate() + 1)
  evening.setHours(20, 0, 0, 0)
  return fieldTime(evening.getTime())
}

/** "Sun 27 Dec, 20:00"; null for a field that is empty or half filled in. */
export function timeWords(field: string, now = Date.now()): string | null {
  const at = new Date(field)
  return Number.isNaN(at.getTime()) ? null : `${dayName(londonDate(at.getTime()), now)}, ${formatLondonClock(at.toISOString())}`
}

/** A night is planned for a time still to come. */
export function stillToCome(field: string, now = Date.now()): boolean {
  return Date.parse(field) > now
}
