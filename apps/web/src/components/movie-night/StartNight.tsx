import { useId, useState } from 'react'
import { useMutation, useQueryClient } from '@tanstack/react-query'
import { Loader2, Popcorn } from 'lucide-react'
import type { MovieNightPerson, MovieNightSession, MovieNightSessionList } from '@mcu/shared/movie-night'

import { PeoplePicker } from '@/components/cinemas/TripPickers'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { createMovieNight } from '@/lib/movie-night-api'
import { withNewNight } from '@/lib/movie-nights'
import { listNames } from '@/lib/people'
import { fieldTime, stillToCome, tomorrowAtEight } from '@/lib/planned-time'
import { queryErrorMessage } from '@/lib/query-state'
import { cn } from '@/lib/utils'

const CHOICE = 'touch-target min-h-11 rounded-md px-3 text-sm font-semibold transition-colors'

/**
 * Plan a movie night: who, when, and Start — AL5 (#422). Whoever is ticked is asked as it starts,
 * so nobody is ticked to begin with (AE10, #355) and the button says who it asks.
 */
export function StartNight({ people, onStarted }: {
  /** Who can be asked; undefined while that is being read. */
  people: MovieNightPerson[] | undefined
  onStarted: (night: MovieNightSession) => void
}) {
  const queryClient = useQueryClient()
  const ids = useId()
  const [asked, setAsked] = useState<ReadonlySet<string>>(() => new Set())
  // Null is tonight. A date that was picked is still there after a look at "Tonight".
  const [planned, setPlanned] = useState<string | null>(null)
  const [lastDate, setLastDate] = useState<string | null>(null)

  const sendTo = (people ?? []).filter((person) => asked.has(person.id))
  const start = useMutation({
    mutationFn: () => createMovieNight(planned ? new Date(planned).toISOString() : undefined, sendTo.map((person) => person.id)),
    onSuccess: (night) => {
      // At the top of the list on the phone at once, as well as read again (see movie-nights.ts).
      queryClient.setQueryData<MovieNightSessionList>(['movie-nights'], (list) => withNewNight(list, night))
      void queryClient.invalidateQueries({ queryKey: ['movie-nights'] })
      onStarted(night)
    },
  })

  function pickDate(field: string) {
    setPlanned(field)
    setLastDate(field)
  }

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
