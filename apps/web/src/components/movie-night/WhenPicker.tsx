import { useId, useState } from 'react'

import { Input } from '@/components/ui/input'
import { fieldTime, smallHours, stillToCome, tomorrowAtEight } from '@/lib/planned-time'
import { cn } from '@/lib/utils'

const CHOICE = 'touch-target min-h-11 rounded-md px-3 text-sm font-semibold transition-colors'

/** When a night is for: tonight (null), or a date and time still to come. */
export function WhenPicker({ planned, onChange, disabled }: {
  planned: string | null
  onChange: (planned: string | null) => void
  disabled?: boolean
}) {
  const ids = useId()
  // A date that was picked is still there after a look at "Tonight".
  const [lastDate, setLastDate] = useState<string | null>(null)
  const badTime = planned !== null && !stillToCome(planned)

  function pickDate(field: string) {
    onChange(field)
    setLastDate(field)
  }

  return (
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
              disabled={disabled}
              onClick={() => (later ? pickDate(planned ?? lastDate ?? tomorrowAtEight()) : onChange(null))}
              className={cn(CHOICE, on ? 'bg-background text-foreground shadow-sm' : 'text-muted-foreground hover:text-foreground')}
            >
              {label}
            </button>
          )
        })}
      </div>
      {planned !== null ? (
        <Input type="datetime-local" aria-label="Date and time" value={planned} min={fieldTime(Date.now())} onChange={(event) => pickDate(event.target.value)} disabled={disabled} />
      ) : smallHours() ? (
        <p className="text-sm text-muted-foreground">A night started now closes at six this morning. For this evening, pick a date.</p>
      ) : null}
      {badTime && planned ? <p role="status" className="text-sm text-muted-foreground">That time has gone. Pick one that’s still to come.</p> : null}
    </div>
  )
}
