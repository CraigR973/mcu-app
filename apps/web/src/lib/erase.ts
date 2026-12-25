import type { EraseEffect, EraseLine, Erased } from '@mcu/shared/people'

/**
 * AS6 (PV59-03): the words around "Remove and erase", shared by the People screen and its dialog.
 */

/** What stands in for an erased person's name where it was kept as text (`services/erase.py`). */
export const ERASED_NAME = 'Someone who left'

/** Names compared as sign-in compares them: spaces tidied, case ignored. */
export function sameName(typed: string, name: string): boolean {
  const tidy = (value: string) => value.trim().split(/\s+/).join(' ').toLocaleLowerCase()
  return tidy(typed) !== '' && tidy(typed) === tidy(name)
}

export function lineText(line: EraseLine): string {
  const others = line.others > 0 ? ` (${line.others} of them other people’s)` : ''
  return line.table === 'profiles' ? line.label : `${line.count.toLocaleString()} ${line.label}${others}`
}

/** One line for the page once it is done: what went, never more than the counts. */
export function erasedSummary(name: string, erased: Erased): string {
  const sum = (effect: EraseEffect) =>
    erased.lines.filter((line) => line.effect === effect).reduce((total, line) => total + line.count, 0)
  const moved = sum('reassigned')
  return `${name} was erased: ${sum('deleted').toLocaleString()} rows deleted${moved ? `, ${moved} moved to you` : ''}.`
}
