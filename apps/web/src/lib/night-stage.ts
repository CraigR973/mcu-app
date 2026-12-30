import type { MovieNightParticipant, MovieNightSession } from '@mcu/shared/movie-night'

import { nightDay, othersIn } from './night-words'
import { listNames } from './people'
import { toldLine, untold } from './told'

/**
 * Where a night has got to for whoever is reading it, and what each step says — AL4 (#422).
 * AT2 (#474): the films are on one shared list, so a night is choosing until one is picked from it.
 */
export type NightStage = 'over' | 'settled' | 'out' | 'choosing'

export function nightStage(night: MovieNightSession, you: string | undefined): NightStage {
  if (night.status !== 'open') return 'over'
  if (night.settled) return 'settled'
  return night.people.find((person) => person.id === you)?.cantMakeIt ? 'out' : 'choosing'
}

/** "tonight"; "on Sat 26 Dec". */
export function whenWords(night: MovieNightSession, now = Date.now()): string {
  const day = nightDay(night, now)
  return day === 'Tonight' ? 'tonight' : `on ${day}`
}

/** "Tonight’s film"; "Film for Sat 26 Dec". */
export function filmHeading(night: MovieNightSession, now = Date.now()): string {
  const day = nightDay(night, now)
  return day === 'Tonight' ? 'Tonight’s film' : `Film for ${day}`
}

/** What somebody who was asked reads first: who wants a film, and for when. Null for whoever
 *  started the night, and once they can't make it themselves. */
export function askedFor(night: MovieNightSession, you: string | undefined, now = Date.now()): string | null {
  const starter = night.people.find((person) => person.id === night.startedById)
  if (!starter || starter.id === you || starter.cantMakeIt) return null
  const day = nightDay(night, now)
  return `${starter.displayName} wants a film for ${day === 'Tonight' ? 'tonight' : day}`
}

/** Beside each person once the film is settled: whether they are in, and whether they know. */
export function inLine(person: MovieNightParticipant, you: string | undefined, now = Date.now()): { words: string; tone: 'in' | 'warn' | 'quiet' } {
  if (person.cantMakeIt) return { words: 'Can’t make it', tone: 'quiet' }
  const told = person.told ?? null
  if (person.id !== you && untold(told)) return { words: toldLine(told, now), tone: told.state === 'notTold' ? 'warn' : 'quiet' }
  if (person.id === you || person.lastSeen) return { words: 'In', tone: 'in' }
  return { words: told ? toldLine(told, now) : 'Not opened yet', tone: 'quiet' }
}

/** Under the film: whose choice it was, and who knows. */
export function settledLine(night: MovieNightSession, you: string | undefined): string {
  const by = night.settled?.by
  const knows = othersIn(night, you).filter((person) => !person.cantMakeIt && person.told?.state === 'told' && person.id !== by?.id).map((person) => person.displayName)
  return [
    by && by.id !== you ? `${by.displayName} settled on it.` : null,
    knows.length > 0 ? `${listNames(knows)} ${knows.length === 1 ? 'has' : 'have'} been told.` : null,
  ].filter(Boolean).join(' ')
}

/** On it, and able to make it. */
export function isOnTheNight(night: MovieNightSession, you: string | undefined): boolean {
  return night.people.some((person) => person.id === you && !person.cantMakeIt)
}

/** Whether a night is under way: its time has come, or it never had one. Ending one still to come
 *  is calling it off (AL5, #422). */
export function hasStarted(night: MovieNightSession, now = Date.now()): boolean {
  return night.plannedStart === null || Date.parse(night.plannedStart) <= now
}

/** Ended before the time it was planned for, so it never happened. */
export function wasCalledOff(night: MovieNightSession): boolean {
  return night.endedAt !== null && night.plannedStart !== null && Date.parse(night.endedAt) < Date.parse(night.plannedStart)
}

/** What ending it does, before it is done: to a night still to come, then to one under way. */
export function endWords(night: MovieNightSession, you: string | undefined, now = Date.now()): string {
  if (!hasStarted(night, now)) {
    const others = othersIn(night, you).filter((person) => !person.cantMakeIt).map((person) => person.displayName)
    return others.length > 0 ? `${listNames(others)} ${others.length === 1 ? 'is' : 'are'} told it’s off.` : 'It’s taken off what’s coming up.'
  }
  if (!night.settled) return 'It’s kept under Past nights with no film. The list stays as it is.'
  return `It’s taken off what’s coming up. ${night.settled.film.title} is kept under Past nights.`
}
