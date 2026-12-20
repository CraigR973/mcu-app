import { Star } from 'lucide-react'

import { RATING_STEPS } from '@/lib/api'
import { cn } from '@/lib/utils'

/** Five stars to tap: a film's own page, and a movie night the morning after (AL5, #422). */
export function Stars({ label, value, onChange, large = false }: {
  label: string
  value: number | null
  onChange: (rating: number | null) => void
  large?: boolean
}) {
  return (
    <div className="flex items-center" role="group" aria-label={label}>
      {RATING_STEPS.filter((step) => Number.isInteger(step)).map((step) => (
        <button
          key={step}
          type="button"
          // Clicking the star you already chose clears the rating — otherwise a
          // rating given by accident can only be changed, never removed.
          onClick={() => onChange(value === step ? null : step)}
          aria-label={`${step} star${step === 1 ? '' : 's'}`}
          aria-pressed={value != null && value >= step}
          className="touch-target inline-flex h-11 w-11 items-center justify-center rounded-md hover:bg-muted focus-visible:ring-2 focus-visible:ring-ring/30"
        >
          <Star
            className={cn(
              large ? 'h-7 w-7' : 'h-5 w-5',
              value != null && value >= step ? 'fill-accent text-accent' : 'text-muted-foreground',
            )}
          />
        </button>
      ))}
    </div>
  )
}
