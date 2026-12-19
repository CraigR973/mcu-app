import type { ReactNode } from 'react'
import { Loader2, X } from 'lucide-react'

import { TripTimes } from '@/components/cinemas/TripPickers'
import { Button } from '@/components/ui/button'
import { Dialog } from '@/components/ui/dialog'
import { pickedTime, TRIP_OFFLINE, tripErrorMessage, type TripDay, type TripTimesStart } from '@/lib/cinema-trips'
import { queryErrorMessage } from '@/lib/query-state'

/**
 * The sheet a trip's time is picked in — AL1 (#422): proposing, suggesting another time, moving.
 * Only the times scroll. What is picked, who is asked and the one button stay in view, where
 * before they came after the last of the film's times. Its height is fixed on a phone, so it does
 * not jump as one day gives way to another.
 */
export function TripSheet({ title, detail, times, today, start, selected, onSelect, children, action, ready, online, sending, error, onSubmit, onClose }: {
  title: string
  detail: string
  /** The film's times, or how asking for them went. */
  times: { days: TripDay[] | null; error?: unknown }
  today: string
  start: TripTimesStart
  selected: string | null
  onSelect: (id: string) => void
  /** Kept in view under the times: who to ask, when proposing. */
  children?: ReactNode
  action: string
  /** Everything but the time, which the sheet checks: one that starts while it is open is unpicked. */
  ready: boolean
  online: boolean
  sending: boolean
  error: { cause: unknown; fallback: string } | null
  onSubmit: () => void
  onClose: () => void
}) {
  const picked = times.days ? pickedTime(times.days, selected) : null
  return (
    <Dialog open onClose={onClose} label={title} className="flex h-[92dvh] flex-col overflow-hidden sm:h-[80dvh]">
      <form
        className="flex min-h-0 flex-1 flex-col"
        onSubmit={(event) => {
          event.preventDefault()
          if (ready && picked && online && !sending) onSubmit()
        }}
      >
        <div className="flex shrink-0 items-start justify-between gap-3 px-4 pb-3 pt-4 sm:px-6">
          <div className="min-w-0">
            <h2 className="section-heading">{title}</h2>
            <p className="mt-1 text-sm text-muted-foreground">{detail}</p>
          </div>
          <Button type="button" variant="ghost" size="icon" className="-mr-2 -mt-1" onClick={onClose} aria-label="Close">
            <X aria-hidden />
          </Button>
        </div>
        <div className="min-h-0 flex-1 overflow-y-auto overscroll-contain px-4 pb-4 sm:px-6">
          {times.days ? (
            <TripTimes days={times.days} today={today} start={start} selected={selected} onSelect={onSelect} disabled={sending} />
          ) : times.error ? (
            <p role="alert" className="text-sm text-destructive">{queryErrorMessage(times.error, 'Could not load the film’s times.')}</p>
          ) : (
            <p className="text-sm text-muted-foreground">Loading the film’s times…</p>
          )}
        </div>
        {children ? <div className="max-h-[30dvh] shrink-0 overflow-y-auto border-t border-border px-4 py-3 sm:px-6">{children}</div> : null}
        <div className="shrink-0 space-y-2.5 border-t border-border px-4 pt-3 sm:px-6">
          <p aria-live="polite" className="flex min-h-5 flex-wrap justify-between gap-x-3 text-sm">
            {picked ? (
              <><span className="font-semibold tabular-nums">{picked.when}</span><span className="text-muted-foreground">{picked.venue}</span></>
            ) : (
              <span className="text-muted-foreground">No time picked yet</span>
            )}
          </p>
          {!online ? <p role="status" className="text-sm font-semibold">{TRIP_OFFLINE}</p> : null}
          {error ? (
            <p role="alert" className="rounded-md border border-destructive/30 bg-destructive/10 px-3 py-2 text-sm text-destructive">
              {tripErrorMessage(error.cause, error.fallback)}
            </p>
          ) : null}
          <Button type="submit" className="w-full" disabled={!ready || !picked || !online || sending}>
            {sending ? <Loader2 className="animate-spin" aria-hidden /> : null}
            {action}
          </Button>
        </div>
      </form>
    </Dialog>
  )
}
