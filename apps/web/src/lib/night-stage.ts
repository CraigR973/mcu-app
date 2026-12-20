import type { WhyNotTold } from '@mcu/shared'
import type { MovieNightCandidate, MovieNightClosest, MovieNightMatch, MovieNightParticipant, MovieNightSession } from '@mcu/shared/movie-night'

import { matchKey, nightDay, othersIn } from './night-words'
import { listNames } from './people'
import { toldLine, untold } from './told'
import { formatLondonClock } from './utils'

/**
 * Where a night has got to for whoever is reading it, and what each step says — AL4 (#422).
 *
 * A match used to be the end of a night, with nobody having said which film it would be. Now a
 * night goes: pick, finish, agree, settle on the film. Anybody can drop out, and one person who
 * never opens it holds nobody up.
 *
 * Everything here is read defensively: a night cached before AL4 carries none of it.
 */
export type NightStage = 'over' | 'settled' | 'out' | 'match' | 'closest' | 'done' | 'choosing'

const isIn = (person: MovieNightParticipant) => person.isIn ?? true
export const hasFinished = (person: MovieNightParticipant | undefined) => Boolean(person?.doneAt)

/** Every film everyone who is in has picked, the latest first. */
export function agreedOn(night: MovieNightSession): MovieNightMatch[] {
  if ((night.matches ?? []).length > 0) return night.matches
  return night.match ? [night.match] : []
}

/**
 * Which screen a night is for this person. ``kept`` is what they agreed on and chose to keep
 * picking past, so it is shown again only once there is another.
 */
export function nightStage(night: MovieNightSession, you: string | undefined, kept: ReadonlySet<string>): NightStage {
  if (night.status !== 'open') return 'over'
  if (night.settled) return 'settled'
  const me = night.people.find((person) => person.id === you)
  if (me?.cantMakeIt) return 'out'
  if (agreedOn(night).some((film) => !kept.has(matchKey(film)))) return 'match'
  if (night.closest) return 'closest'
  return hasFinished(me) ? 'done' : 'choosing'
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

/** And how a night works, to somebody who may never have been on one. */
export function howItWorks(night: MovieNightSession, now = Date.now()): string {
  const film = nightDay(night, now) === 'Tonight' ? 'tonight’s film' : 'the film'
  return `Pick every film you’d happily watch. When you all pick the same one, that’s ${film}. Picks stay private until then.`
}

/** Asked, has not opened it, and has not said they can't make it: a match does not wait for them. */
export function notOpened(night: MovieNightSession, you: string | undefined): MovieNightParticipant[] {
  return othersIn(night, you).filter((person) => !isIn(person) && !person.cantMakeIt)
}

/** "Sam hasn’t opened it yet."; "Sam and Robin haven’t opened it yet." */
export function notOpenedLine(people: MovieNightParticipant[]): string {
  return `${listNames(people.map((person) => person.displayName))} ${people.length === 1 ? 'hasn’t' : 'haven’t'} opened it yet.`
}

/** Who a match waits for: the others who are in and have not finished. ``choosing`` have it open
 *  now; ``quiet`` do not, and need not be waited for. */
export function waitingFor(night: MovieNightSession, you: string | undefined): { choosing: MovieNightParticipant[]; quiet: MovieNightParticipant[] } {
  const others = othersIn(night, you).filter((person) => isIn(person) && !hasFinished(person))
  return { choosing: others.filter((person) => person.choosingNow), quiet: others.filter((person) => !person.choosingNow) }
}

/** "Mark is still choosing."; "Mark and Sam are still choosing." */
export function choosingLine(people: MovieNightParticipant[]): string {
  return `${listNames(people.map((person) => person.displayName))} ${people.length === 1 ? 'is' : 'are'} still choosing.`
}

/** "Sam was last here at 20:14, and hasn’t finished." */
export function quietLine(person: MovieNightParticipant): string {
  const seen = person.lastSeen ? `was last here at ${formatLondonClock(person.lastSeen)} and ` : ''
  return `${person.displayName} ${seen}hasn’t finished picking.`
}

/** "You'll be told" is said only to somebody who will be, as it happens (#429). */
export function finishedLine(picks: number, because?: WhyNotTold | null): string {
  if (picks === 0) return 'You didn’t pick any, so there can’t be a match unless you do.'
  return `You picked ${String(picks)}. ${because ? `${whyNotTold(because)}, so look back here for a match.` : 'You’ll be told the moment there’s a match.'}`
}

function whyNotTold(because: WhyNotTold): string {
  switch (because) {
    case 'quietHours': return 'It’s your quiet hours'
    case 'dailyRoundUp': return 'Your notifications come once a day'
    case 'switchedOff': return 'Your movie night notifications are off'
    default: return 'Your phone isn’t getting notifications'
  }
}

/** Whether Settings is where to put that right. Quiet hours and the daily round-up are doing what
 *  they are for. */
export function canTurnOn(because?: WhyNotTold | null): boolean {
  return Boolean(because) && because !== 'quietHours' && because !== 'dailyRoundUp'
}

/** Films somebody else has put forward since you finished: you may never have seen them. Not the
 *  ones already shown as having come closest. */
export function addedSince(night: MovieNightSession, cards: MovieNightCandidate[], me: MovieNightParticipant | undefined): MovieNightCandidate[] {
  const finished = me?.doneAt ? Date.parse(me.doneAt) : null
  if (finished === null) return []
  const shown = new Set((night.closest ?? []).map((near) => near.film.suggestionId))
  return cards.filter((card) => card.suggestedById !== me?.id && card.suggestedAt && Date.parse(card.suggestedAt) > finished && !shown.has(card.suggestionId))
}

/** "You picked it"; "Mark picked it"; "You and Sam picked it". */
export function whoChose(near: MovieNightClosest, you: string | undefined): string {
  const others = near.pickedBy.filter((person) => person.id !== you).map((person) => person.displayName)
  return `${listNames([...(others.length < near.pickedBy.length ? ['You'] : []), ...others])} picked it`
}

/** "1917"; "1917 and 2 more". */
export function andMore(titles: string[]): string {
  const more = titles.length - 1
  return `${titles[0] ?? ''}${more > 0 ? ` and ${String(more)} more` : ''}`
}

/** "Heat isn’t a match any more…": they were told it was, and their phone may still say so. Why is
 *  one of two things: somebody who is in has not picked it, or there is nobody left to agree with. */
export function lapsedLine(night: MovieNightSession, you: string | undefined): string | null {
  const titles = night.lapsed ?? []
  if (titles.length === 0) return null
  const one = titles.length === 1
  const why = othersIn(night, you).some(isIn) ? `not everyone who’s in has picked ${one ? 'it' : 'them'}` : 'nobody else is in'
  return `${andMore(titles)} ${one ? 'isn’t a match' : 'aren’t matches'} any more: ${why}.`
}

/** Beside each person once the film is settled: whether they are in, and whether they know. */
export function inLine(person: MovieNightParticipant, you: string | undefined, now = Date.now()): { words: string; tone: 'in' | 'warn' | 'quiet' } {
  if (person.cantMakeIt) return { words: 'Can’t make it', tone: 'quiet' }
  const told = person.told ?? null
  if (person.id !== you && untold(told)) return { words: toldLine(told, now), tone: told.state === 'notTold' ? 'warn' : 'quiet' }
  if (isIn(person)) return { words: 'In', tone: 'in' }
  return { words: told ? toldLine(told, now) : 'Not opened yet', tone: 'quiet' }
}

/** Under the film: whose choice it was, who knows, that there is nothing left to pick, and what
 *  happens next (AL5, #422). Somebody who can't make it is not asked whether they watched it. */
export function settledLine(night: MovieNightSession, you: string | undefined, now = Date.now()): string {
  const by = night.settled?.by
  const knows = othersIn(night, you).filter((person) => isIn(person) && person.told?.state === 'told' && person.id !== by?.id).map((person) => person.displayName)
  const asks = isOnTheNight(night, you) && !night.watched
  return [
    by && by.id !== you ? `${by.displayName} settled on it.` : null,
    knows.length > 0 ? `${listNames(knows)} ${knows.length === 1 ? 'has' : 'have'} been told.` : null,
    asks ? `Picking is closed, and ${nightDay(night, now) === 'Tonight' ? 'tomorrow the app asks' : 'the app asks the morning after'} if you watched it.` : 'Picking is closed.',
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
  if (!night.settled) return 'Nobody can pick any more after that. The films and everyone’s picks are kept, under Past nights.'
  const asked = isOnTheNight(night, you) ? 'if you watched' : 'whoever was in if they watched'
  return `It’s taken off what’s coming up. Tomorrow the app still asks ${asked} ${night.settled.film.title}.`
}
