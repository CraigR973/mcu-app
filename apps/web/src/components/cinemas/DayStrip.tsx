import { useLayoutEffect, useRef } from 'react'

import { dayAndDate, shortDay } from '@/lib/cinemas'
import { cn } from '@/lib/utils'

import { CHIP, CHIP_OFF, CHIP_ON } from './chip-styles'

interface DayChipsProps {
  days: string[]
  /** The day picked; null for All days. */
  selected: string | null
  today: string
  /** The days with something to show; any other is greyed. Omitted when every day has. */
  showing?: Set<string>
  onPick: (day: string | null) => void
}

/** A chip per day, scrolling sideways; All days first where a list can show them all. */
export function DayChips({ days, selected, today, showing, onPick, all = false }: DayChipsProps & { all?: boolean }) {
  const strip = useRef<HTMLDivElement>(null)
  // Opened on a day further along than the screen is wide, its chip is brought into sight, once:
  // after that the strip stays where the reader's thumb left it (AL1, #422).
  useLayoutEffect(() => {
    const row = strip.current
    const on = row?.querySelector<HTMLElement>('[aria-pressed="true"]')
    if (row && on) row.scrollLeft = on.offsetLeft - (row.clientWidth - on.clientWidth) / 2
  }, [])
  return (
    <div ref={strip} role="group" aria-label="Day" className="relative flex gap-2 overflow-x-auto pb-1">
      {/* AF3: All days leads, so the default choice is in sight rather than at the far end. */}
      {all ? <button type="button" aria-pressed={selected === null} onClick={() => onPick(null)} className={cn(CHIP, selected === null ? CHIP_ON : CHIP_OFF)}>All days</button> : null}
      {days.map((day) => {
        const empty = showing !== undefined && !showing.has(day)
        return (
          <button
            key={day}
            type="button"
            aria-pressed={selected === day}
            aria-label={dayAndDate(day)}
            title={empty ? 'Nothing showing' : undefined}
            onClick={() => onPick(day)}
            className={cn(CHIP, selected === day ? CHIP_ON : CHIP_OFF, empty && selected !== day && 'border-dashed text-muted-foreground opacity-60')}
          >
            {shortDay(day, today)}
          </button>
        )
      })}
    </div>
  )
}

/**
 * The day strip — AE5 (#355, point 4), shared since AF3 (#372) by At the cinema and each film's
 * page: All days first, then a chip per day, scrolling sideways and pinned while the times scroll
 * under it. A day with nothing under the current choice is greyed, not hidden.
 */
export function DayStrip(props: DayChipsProps) {
  return (
    <div className="sticky top-0 z-10 -mx-4 border-b border-border bg-background/95 px-4 py-2 backdrop-blur sm:-mx-6 sm:px-6 lg:-mx-8 lg:px-8">
      <DayChips {...props} all />
    </div>
  )
}
