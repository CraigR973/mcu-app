import { useId, useState } from 'react'
import type { TripPerson } from '@mcu/shared'
import { Check, ChevronDown } from 'lucide-react'

import { DayChips } from '@/components/cinemas/DayStrip'
import { ProfileAvatar } from '@/components/ProfileAvatar'
import { clock, dayHeading, type ProgrammeShowing, type ProgrammeVenue } from '@/lib/cinemas'
import { countTimes, eveningTimes, FOLD_OVER, tripClock, type TripDay, type TripTimesStart } from '@/lib/cinema-trips'
import { cn, formatDate } from '@/lib/utils'

/**
 * Pick one time — AL1 (#422): a day, then its evening or all of it, then the times by cinema.
 * One picker for proposing a trip, suggesting another time and moving one; before it, each listed
 * every time of the fortnight, 949 of them for one film. A day with more than `FOLD_OVER` times on
 * show folds to a row a cinema. Each time is a toggle named for screen readers by its time, cinema
 * and day. What is picked stays picked while other days are looked at.
 */
export function TripTimes({ days, today, start, selected, onSelect, disabled }: {
  days: TripDay[]; today: string; start: TripTimesStart; selected: string | null; onSelect: (id: string) => void; disabled?: boolean
}) {
  const [picked, setPicked] = useState(start.day)
  const [whole, setWhole] = useState(start.whole ?? false)
  const [open, setOpen] = useState<ReadonlySet<string>>(() => new Set(start.venueId ? [start.venueId] : []))
  const shown = days.find(({ day }) => day === picked) ?? days[0]
  if (!shown) return <p className="text-sm text-muted-foreground">No other confirmed times are listed for this film now.</p>

  const evening = eveningTimes(shown.cinemas)
  const all = countTimes(shown.cinemas)
  const late = countTimes(evening)
  const onShow = whole || late === 0 ? shown.cinemas : evening
  // The trip's own cinema leads when its time is being changed.
  const cinemas = [...onShow].sort((a, b) => Number(b.venue.id === start.venueId) - Number(a.venue.id === start.venueId))
  const folds = cinemas.length > 1 && countTimes(cinemas) > FOLD_OVER
  const heading = dayHeading(shown.day, today)
  const times = (venue: ProgrammeVenue, showings: ProgrammeShowing[]) => (
    <ul className="flex flex-wrap gap-2">
      {showings.map((showing) => {
        const on = selected === showing.id
        const label = tripClock(showing.startsAtUtc, showing.formats)
        return (
          <li key={showing.id}>
            <button
              type="button"
              aria-pressed={on}
              disabled={disabled}
              aria-label={`${label} at ${venue.name}, ${heading}`}
              onClick={() => onSelect(showing.id)}
              className={cn(
                'touch-target min-h-11 min-w-[4.5rem] rounded-md border px-3 py-1.5 text-sm font-semibold tabular-nums transition-colors disabled:opacity-50',
                on ? 'border-primary bg-primary text-primary-foreground' : 'border-border bg-background hover:border-primary/45 hover:bg-primary/5',
              )}
            >
              {label}
            </button>
          </li>
        )
      })}
    </ul>
  )

  return (
    <div className="space-y-3">
      <DayChips days={days.map(({ day }) => day)} selected={shown.day} today={today} onPick={(day) => setPicked(day)} />
      {late === 0 ? (
        <p className="text-sm text-muted-foreground">Nothing in the evening, so this is the whole day.</p>
      ) : late < all ? (
        <div role="group" aria-label="Time of day" className="grid grid-cols-2 gap-1 rounded-lg bg-muted p-1">
          {([['Evening', late, false], ['All day', all, true]] as const).map(([name, count, value]) => (
            <button
              key={name}
              type="button"
              aria-pressed={whole === value}
              onClick={() => setWhole(value)}
              className={cn('touch-target min-h-11 rounded-md px-3 text-sm font-semibold tabular-nums transition-colors', whole === value ? 'bg-background text-foreground shadow-sm' : 'text-muted-foreground hover:text-foreground')}
            >
              {name} · {count}
            </button>
          ))}
        </div>
      ) : null}
      <ul aria-label={heading} className="divide-y divide-border border-y border-border">
        {cinemas.map(({ venue, showings }) => {
          const first = showings[0]
          const last = showings[showings.length - 1]
          if (!folds || !first || !last) {
            return (
              <li key={venue.id} className={cn('py-2.5', showings.length === 1 ? 'flex items-center justify-between gap-3' : 'space-y-2')}>
                <p className="min-w-0 text-sm font-semibold">{venue.name}</p>
                {times(venue, showings)}
              </li>
            )
          }
          const expanded = open.has(venue.id)
          return (
            <li key={venue.id}>
              <button
                type="button"
                aria-expanded={expanded}
                onClick={() => setOpen((current) => {
                  const next = new Set(current)
                  if (!next.delete(venue.id)) next.add(venue.id)
                  return next
                })}
                className="flex min-h-14 w-full items-center gap-3 py-2 text-left"
              >
                <span className="min-w-0 flex-1">
                  <span className="block text-sm font-semibold">{venue.name}</span>
                  <span className="block text-xs tabular-nums text-muted-foreground">
                    {showings.length === 1 ? clock(first.startsAtUtc) : `${String(showings.length)} times, ${clock(first.startsAtUtc)} to ${clock(last.startsAtUtc)}`}
                  </span>
                </span>
                <ChevronDown aria-hidden className={cn('size-4 shrink-0 text-muted-foreground transition-transform', expanded && 'rotate-180')} />
              </button>
              {expanded ? <div className="pb-3">{times(venue, showings)}</div> : null}
            </li>
          )
        })}
      </ul>
    </div>
  )
}

/** AE6 (#355, point 6): "Seen · 12 Mar 2024", or "Not seen". */
function seenLine(lastWatchedOn: string | null | undefined): string {
  return lastWatchedOn ? `Seen · ${formatDate(lastWatchedOn)}` : 'Not seen'
}

/** Pick people: everyone who can be invited, none ticked (#345 §6). Nothing assumes two. Since
 *  AE6, asked for a matched film (`seenKnown`), each person says whether they have seen it, as the
 *  box's description, so the box keeps the person's name alone. Since AL1 (#422) a chip each,
 *  ticked by its face turning to a tick as well as by colour. */
export function PeoplePicker({ people, chosen, onChange, disabled, seenKnown = false }: {
  people: (TripPerson & { lastWatchedOn?: string | null })[]; chosen: ReadonlySet<string>; onChange: (next: Set<string>) => void; disabled?: boolean; seenKnown?: boolean
}) {
  const ids = useId()
  if (people.length === 0) return <p className="text-sm text-muted-foreground">There is nobody else to invite.</p>
  return (
    <ul className="flex flex-wrap gap-2">
      {people.map((person) => {
        const seenId = `${ids}-seen-${person.profileId}`
        const on = chosen.has(person.profileId)
        return (
          <li key={person.profileId}>
            <label
              className={cn(
                'relative flex min-h-12 items-center gap-2.5 rounded-full border py-1 pl-1.5 pr-4 transition-colors has-[:focus-visible]:ring-2 has-[:focus-visible]:ring-ring/60',
                on ? 'border-primary bg-primary/15' : 'border-input bg-background hover:border-primary/45',
                disabled && 'opacity-50',
              )}
            >
              <input
                type="checkbox"
                className="absolute inset-0 size-full cursor-pointer opacity-0"
                aria-label={person.displayName}
                checked={on}
                disabled={disabled}
                aria-describedby={seenKnown ? seenId : undefined}
                onChange={(event) => {
                  const next = new Set(chosen)
                  if (event.target.checked) next.add(person.profileId)
                  else next.delete(person.profileId)
                  onChange(next)
                }}
              />
              {on ? (
                <span aria-hidden className="grid size-9 shrink-0 place-items-center rounded-full bg-primary text-primary-foreground"><Check className="size-4" /></span>
              ) : (
                <ProfileAvatar profileId={person.profileId} name={person.displayName} />
              )}
              <span className="min-w-0 leading-tight">
                <span className="block max-w-[10rem] truncate text-sm font-semibold">{person.displayName}</span>
                {seenKnown ? <span id={seenId} className="block text-xs text-muted-foreground">{seenLine(person.lastWatchedOn)}</span> : null}
              </span>
            </label>
          </li>
        )
      })}
    </ul>
  )
}
