import { dayName } from './night-words'
import { formatLondonClock, londonDate } from './utils'

/** A night's time as a date and time field has it, and in words — AL5 (#422), for starting one and
 *  for moving one. The field is on the phone's own clock; the words are London's, as every other
 *  time in the app is. */

export function fieldTime(at: number): string {
  return new Date(at - new Date(at).getTimezoneOffset() * 60_000).toISOString().slice(0, 16)
}

/** Eight tomorrow evening: where a night that is not tonight begins. */
export function tomorrowAtEight(now = Date.now()): string {
  const evening = new Date(now)
  evening.setDate(evening.getDate() + 1)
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
