import { useId, useState } from 'react'
import { useMutation, useQueryClient } from '@tanstack/react-query'
import { ChevronDown, Loader2, Popcorn } from 'lucide-react'
import type { MovieNightPerson, MovieNightSession, MovieNightSessionList } from '@mcu/shared/movie-night'

import { PeoplePicker } from '@/components/cinemas/TripPickers'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { TMDB_GENRES } from '@/lib/api'
import { createMovieNight, type FilmForNight, type MovieNightFilters } from '@/lib/movie-night-api'
import { withNewNight } from '@/lib/movie-nights'
import { listNames } from '@/lib/people'
import { fieldTime, stillToCome, tomorrowAtEight } from '@/lib/planned-time'
import { queryErrorMessage } from '@/lib/query-state'
import { cn } from '@/lib/utils'

/** The filters that matter on the night — AE10 (#355), in place of the year box no night used. */
const FILTERS = [
  { key: 'underTwoHours', label: 'Under two hours' },
  { key: 'inNeitherDiary', label: 'In nobody’s diary' },
  { key: 'fourK', label: '4K' },
] as const

type FilterKey = (typeof FILTERS)[number]['key']

const CHOICE = 'touch-target min-h-11 rounded-md px-3 text-sm font-semibold transition-colors'

/**
 * Start a movie night: who, when, and Start — AL5 (#422). On the tab, and over a film's page, where
 * that film is the night's first idea. The filters wait behind "Narrow it down", which says what is
 * on while it is closed. Whoever is ticked is asked as it starts, so nobody is ticked to begin with
 * (AE10, #355) and the button says who it asks.
 */
export function StartNight({ people, film, onStarted }: {
  /** Who can be asked; undefined while that is being read. */
  people: MovieNightPerson[] | undefined
  film?: FilmForNight
  onStarted: (night: MovieNightSession) => void
}) {
  const queryClient = useQueryClient()
  const ids = useId()
  const [asked, setAsked] = useState<ReadonlySet<string>>(() => new Set())
  const [ticked, setTicked] = useState<ReadonlySet<FilterKey>>(() => new Set())
  const [genre, setGenre] = useState('')
  const [narrowing, setNarrowing] = useState(false)
  // Null is tonight. A date that was picked is still there after a look at "Tonight".
  const [planned, setPlanned] = useState<string | null>(null)
  const [lastDate, setLastDate] = useState<string | null>(null)

  const sendTo = (people ?? []).filter((person) => asked.has(person.id))
  const start = useMutation({
    mutationFn: () => {
      const filters: MovieNightFilters = {}
      for (const key of ticked) filters[key] = true
      if (genre) filters.genre = genre
      return createMovieNight(filters, planned ? new Date(planned).toISOString() : undefined, sendTo.map((person) => person.id), film)
    },
    onSuccess: (night) => {
      // At the top of the list on the phone at once, as well as read again (see movie-nights.ts).
      queryClient.setQueryData<MovieNightSessionList>(['movie-nights'], (list) => withNewNight(list, night))
      void queryClient.invalidateQueries({ queryKey: ['movie-nights'] })
      onStarted(night)
    },
  })

  function toggle(key: FilterKey) {
    setTicked((current) => {
      const next = new Set(current)
      if (!next.delete(key)) next.add(key)
      return next
    })
  }

  function pickDate(field: string) {
    setPlanned(field)
    setLastDate(field)
  }

  const narrowed = [...FILTERS.filter((filter) => ticked.has(filter.key)).map((filter) => filter.label), ...(genre ? [genre] : [])]
  const badTime = planned !== null && !stillToCome(planned)
  const nobody = people !== undefined && people.length > 0 && sendTo.length === 0
  return (
    <form className="space-y-4" onSubmit={(event) => { event.preventDefault(); start.mutate() }}>
      <fieldset className="space-y-2" aria-busy={people === undefined}>
        <legend className="field-label">Who’s in?</legend>
        {people === undefined ? (
          // One row of chips' height while the people load, so nothing below moves as they arrive:
          // a Start tapped just then used to land where the button had been (CI, 11 Nov, 15 Dec).
          <ul aria-label="Who you can ask"><li className="flex min-h-12 items-center text-sm text-muted-foreground">Finding who you can ask…</li></ul>
        ) : (
          <PeoplePicker
            people={people.map((person) => ({ profileId: person.id, displayName: person.displayName, isYou: false }))}
            chosen={asked}
            onChange={setAsked}
            disabled={start.isPending}
          />
        )}
      </fieldset>

      <div>
        <button type="button" aria-expanded={narrowing} aria-controls={`${ids}-narrow`} onClick={() => setNarrowing(!narrowing)} className="flex min-h-12 w-full items-center gap-2 text-left text-sm font-semibold">
          <span className="shrink-0">Narrow it down</span>
          <span className="min-w-0 flex-1 truncate text-right font-normal text-muted-foreground">{narrowed.join(', ') || 'Any film'}</span>
          <ChevronDown aria-hidden className={cn('size-4 shrink-0 text-muted-foreground transition-transform', narrowing && 'rotate-180')} />
        </button>
        {narrowing ? (
          <div id={`${ids}-narrow`} role="group" aria-label="Narrow it down" className="mt-1 flex flex-wrap gap-2">
            {FILTERS.map((filter) => (
              <label key={filter.key} className="inline-flex min-h-11 cursor-pointer items-center gap-2 rounded-full border border-input px-3 text-sm has-[:checked]:border-primary has-[:checked]:bg-primary/10">
                <input type="checkbox" className="size-4 accent-primary" checked={ticked.has(filter.key)} onChange={() => toggle(filter.key)} disabled={start.isPending} />
                {filter.label}
              </label>
            ))}
            <select className="select-control w-auto" aria-label="Genre" value={genre} onChange={(event) => setGenre(event.target.value)} disabled={start.isPending}>
              <option value="">Any genre</option>
              {TMDB_GENRES.map((option) => <option key={option.id} value={option.name}>{option.name}</option>)}
            </select>
          </div>
        ) : null}
      </div>

      <div className="space-y-2">
        <p id={`${ids}-when`} className="field-label">When?</p>
        <div role="group" aria-labelledby={`${ids}-when`} className="grid grid-cols-2 gap-1 rounded-lg bg-muted p-1">
          {([['Tonight', false], ['Pick a date', true]] as const).map(([label, later]) => {
            const on = (planned !== null) === later
            return (
              <button
                key={label}
                type="button"
                aria-pressed={on}
                disabled={start.isPending}
                onClick={() => (later ? pickDate(planned ?? lastDate ?? tomorrowAtEight()) : setPlanned(null))}
                className={cn(CHOICE, on ? 'bg-background text-foreground shadow-sm' : 'text-muted-foreground hover:text-foreground')}
              >
                {label}
              </button>
            )
          })}
        </div>
        {planned !== null ? (
          <Input type="datetime-local" aria-label="Date and time" value={planned} min={fieldTime(Date.now())} onChange={(event) => pickDate(event.target.value)} disabled={start.isPending} />
        ) : null}
        {badTime && planned ? <p role="status" className="text-sm text-muted-foreground">That time has gone. Pick one that’s still to come.</p> : null}
      </div>

      <Button type="submit" className="h-auto min-h-11 w-full whitespace-normal" disabled={start.isPending || people === undefined || nobody || badTime}>
        {start.isPending ? <Loader2 className="animate-spin" aria-hidden /> : <Popcorn aria-hidden />}
        {nobody ? 'Choose who’s in' : badTime ? 'Pick a date and time' : sendTo.length > 0 ? `Start and ask ${listNames(sendTo.map((person) => person.displayName))}` : 'Start a movie night'}
      </Button>
      {start.isError ? <p role="alert" className="text-sm text-destructive">{queryErrorMessage(start.error, 'Could not start a movie night.')}</p> : null}
    </form>
  )
}
