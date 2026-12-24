/** Small rules for Home's rows — Batch W2. Kept apart from the components, which each export one. */

import type { CompletionSet } from '@mcu/shared'

/**
 * Completion's cards, closest to complete first (#249): the sets with the fewest films
 * missing lead, since one or two more discs would finish them; a finished set follows the
 * unfinished ones; ties go to the higher share, then the name.
 */
export function closestToComplete(sets: CompletionSet[]): CompletionSet[] {
  return [...sets].sort((a, b) => {
    const aDone = a.missingCount === 0
    const bDone = b.missingCount === 0
    if (aDone !== bDone) return aDone ? 1 : -1
    if (a.missingCount !== b.missingCount) return a.missingCount - b.missingCount
    if (a.percentComplete !== b.percentComplete) return b.percentComplete - a.percentComplete
    return a.setName.localeCompare(b.setName)
  })
}

/** What Home's Closest to complete shows — AR1 (#449). */
export interface HomeCompletion {
  /** Sets one film from complete, at most two: the lead, film first. */
  lastFilm: CompletionSet[]
  /** With none one film away, the closest set when it has up to three missing: its posters. */
  near: CompletionSet | null
  /** Then rows: the closest actor set unless the lead is one, then the next closest. */
  rows: CompletionSet[]
  /** Every complete set, which used to sort to the foot of a list Home never reached. */
  completed: CompletionSet[]
}

/** Sets one film away, led by their film, at most this many. */
export const LAST_FILM_SHOWN = 2
/** The closest set's films shown as posters when it is this close or closer. */
export const NEAR_MISSING = 3

/**
 * AR1 (#449): Closest to complete ranked by fewest missing showed the same three director sets
 * every day (13 to 122 films each, against actors' 50 to 159), and hid the complete ones. Home now
 * leads with the film that would finish a set, keeps an actor's set in sight, and names what is
 * complete. Still `shown` sets in all, besides the complete ones.
 */
export function homeCompletion(sets: CompletionSet[], shown = 3): HomeCompletion {
  const ranked = closestToComplete(sets)
  const open = ranked.filter((set) => set.missingCount > 0)
  const completed = ranked.filter((set) => set.missingCount === 0)
  const lastFilm = open.filter((set) => set.missingCount === 1).slice(0, LAST_FILM_SHOWN)
  const first = open.at(0)
  const near = lastFilm.length === 0 && first && first.missingCount <= NEAR_MISSING ? first : null
  const lead = near ? [near] : lastFilm
  const used = new Set(lead.map((set) => set.id))
  const rows: CompletionSet[] = []
  const take = (set: CompletionSet | undefined) => {
    if (!set || used.has(set.id) || lead.length + rows.length >= shown) return
    rows.push(set)
    used.add(set.id)
  }
  if (lead.length === 0) take(first)
  if (![...lead, ...rows].some((set) => set.setType === 'actor')) take(open.find((set) => set.setType === 'actor' && !used.has(set.id)))
  for (const set of open) take(set)
  return { lastFilm, near, rows, completed }
}

/** "A year ago", "3 years ago": On this day's line under each poster. */
export function yearsAgo(years: number): string {
  return years === 1 ? 'A year ago' : `${String(years)} years ago`
}
