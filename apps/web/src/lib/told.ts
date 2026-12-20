import type { Told } from '@mcu/shared'

import { listNames } from './people'
import { formatDayMonth, formatLondonClock, londonDate } from './utils'

/**
 * Whether somebody asked to a movie night or a cinema trip has been told of it, in words — AL3
 * (#422). "Sent" used to be said whether or not anything had arrived.
 */

const JUST_NOW = 5 * 60_000

/** "Told just now", "Told 20:14", "Told 18 Dec"; "Held until 07:00"; "Not told yet". */
export function toldLine(told: Told, now = Date.now()): string {
  if (told.state === 'notTold' || told.at === null) return told.state === 'told' ? 'Told' : 'Not told yet'
  const at = Date.parse(told.at)
  if (told.state === 'held') return at > now ? `Held until ${formatLondonClock(told.at)}` : 'Not told yet'
  if (now - at < JUST_NOW) return 'Told just now'
  return `Told ${londonDate(at) === londonDate(now) ? formatLondonClock(told.at) : formatDayMonth(londonDate(at))}`
}

/** Asked, and nothing has reached them: what offers the link to send. */
export function untold(told: Told | null | undefined): told is Told {
  return Boolean(told) && told?.state !== 'told'
}

/** "Robin not told yet", on the card of a trip or a movie night; past two people, how many. */
export function notToldLine(people: { displayName: string; told?: Told | null }[]): string | null {
  const names = people.filter((person) => untold(person.told)).map((person) => person.displayName)
  if (names.length === 0) return null
  return `${names.length > 2 ? String(names.length) : listNames(names)} not told yet`
}

/** Why nothing has reached them, as the start of a sentence. A hold ends at its time, and what was
 *  held goes out after it: the jobs that send run once or twice a day. */
function why(told: Told, name: string): string {
  const at = told.at ? formatLondonClock(told.at) : 'later'
  // Not held, because by the time it could go the evening would be over (AL4, #422).
  if (told.state === 'notTold' && told.why === 'quietHours') return `It was ${name}’s quiet hours, so the app didn’t send it`
  if (told.state === 'notTold' && told.why === 'dailyRoundUp') return `${name} gets notifications once a day, too late for this`
  switch (told.why) {
    case 'quietHours': return `${name}’s quiet hours run until ${at}`
    case 'dailyRoundUp': return `${name} gets notifications once a day, next after ${at}`
    case 'noPhone': return `${name} has no phone set up for notifications`
    case 'switchedOff': return `${name} has these notifications switched off`
    case 'waiting': return 'The app hasn’t managed to send it yet'
    default: return `The app couldn’t reach ${name}`
  }
}

/** For a movie night's sheet: why, and that the link does the same. */
export function untoldOnNight(told: Told, name: string): string {
  if (told.state === 'held') {
    return `${why(told, name)}${told.why === 'quietHours' ? ', and the app tells them after that' : ''}. Send the link yourself if it can’t wait.`
  }
  const reason = told.why === 'noPhone' || told.why === 'switchedOff' ? `${why(told, name)}, so the app can’t reach them` : why(told, name)
  return `${reason}. Send the link yourself and they’ll land on this night.`
}

/** For a trip's page, under the person's name. */
export function untoldOnTrip(told: Told, name: string): string {
  return told.state === 'held'
    ? `${why(told, name)}. Send the link yourself if it can’t wait.`
    : `${why(told, name)}, so send the link yourself.`
}
