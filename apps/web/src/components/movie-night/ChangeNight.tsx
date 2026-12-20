import { useState, type ReactNode } from 'react'
import type { MovieNightSession } from '@mcu/shared/movie-night'

import { NightSheet } from '@/components/movie-night/NightSheet'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { endWords, hasStarted, isOnTheNight } from '@/lib/night-stage'
import { othersIn } from '@/lib/night-words'
import { listNames } from '@/lib/people'
import { fieldTime, stillToCome, timeWords, tomorrowAtEight } from '@/lib/planned-time'
import { formatLondonClock } from '@/lib/utils'

/** "Planned for 20:00", and the way to move it for whoever started the night — AL5 (#422). */
export function PlannedLine({ night, onMove, className }: { night: MovieNightSession; onMove?: () => void; className?: string }) {
  if (!night.plannedStart) return null
  return (
    <div className={`flex min-h-6 items-center gap-1 text-sm ${className ?? ''}`}>
      <p className="font-semibold">Planned for {formatLondonClock(night.plannedStart)}</p>
      {onMove ? <button type="button" aria-haspopup="dialog" onClick={onMove} className="-my-2.5 inline-flex min-h-11 items-center px-2 font-semibold text-primary hover:underline">Move it</button> : null}
    </div>
  )
}

/** What can be done about the night itself, at the foot of every screen while it is open. */
export function NightFoot({ busy, onCantMakeIt, onMove, onEnd, children }: {
  busy: boolean
  /** Left out where it is said elsewhere on the screen. */
  onCantMakeIt?: () => void
  /** Only whoever started it, and only where there is no planned time to say it beside. */
  onMove?: () => void
  onEnd?: () => void
  children?: ReactNode
}) {
  return (
    <div className="flex flex-wrap items-center justify-center gap-x-1">
      {children}
      {onCantMakeIt ? <Button type="button" variant="ghost" className="px-3" onClick={onCantMakeIt} disabled={busy}>Can’t make it</Button> : null}
      {onMove ? <Button type="button" variant="ghost" className="px-3" aria-haspopup="dialog" onClick={onMove} disabled={busy}>Move it</Button> : null}
      {onEnd ? <Button type="button" variant="ghost" className="px-3" aria-haspopup="dialog" onClick={onEnd} disabled={busy}>End it for everyone</Button> : null}
    </div>
  )
}

/** Another time, or a first one, from whoever started the night — AL5 (#422). Everybody else is
 *  told, and asked again: whoever said they can't make the old time may make the new one. */
export function MoveSheet({ night, you, busy, problem, onMove, onClose }: {
  night: MovieNightSession
  you: string | undefined
  busy: boolean
  problem: string | null
  onMove: (plannedStart: string) => void
  onClose: () => void
}) {
  const [now] = useState(() => (night.plannedStart && Date.parse(night.plannedStart) > Date.now() ? fieldTime(Date.parse(night.plannedStart)) : null))
  const [field, setField] = useState(() => now ?? tomorrowAtEight())
  const others = othersIn(night, you).map((person) => person.displayName)
  const words = timeWords(field)
  const gone = words !== null && !stillToCome(field)
  return (
    <NightSheet
      title="Move it to another time"
      detail={others.length > 0 ? `${listNames(others)} ${others.length === 1 ? 'is' : 'are'} told, and asked again if they can make it.` : 'Nobody else is on it yet.'}
      onClose={onClose}
    >
      <form className="space-y-3" onSubmit={(event) => { event.preventDefault(); onMove(new Date(field).toISOString()) }}>
        <label className="block text-sm">
          <span className="field-label">When?</span>
          <Input type="datetime-local" value={field} min={fieldTime(Date.now())} onChange={(event) => setField(event.target.value)} disabled={busy} />
        </label>
        {gone ? <p role="status" className="text-sm text-muted-foreground">That time has gone. Pick one that’s still to come.</p> : null}
        {problem ? <p role="alert" className="text-sm text-destructive">{problem}</p> : null}
        <Button type="submit" className="w-full" disabled={busy || words === null || gone || field === now}>
          {words === null || gone || field === now ? 'Pick a new time' : `Move it to ${words}`}
        </Button>
      </form>
    </NightSheet>
  )
}

/** Ending a night ends it for everyone on it, so it is asked about first — AL5 (#422). Somebody who
 *  only means that they can't come is shown how to say so. */
export function EndSheet({ night, you, busy, problem, onEnd, onCantMakeIt, onClose }: {
  night: MovieNightSession
  you: string | undefined
  busy: boolean
  problem: string | null
  onEnd: () => void
  onCantMakeIt: () => void
  onClose: () => void
}) {
  const mayMean = night.startedById !== null && night.startedById !== you && isOnTheNight(night, you)
  return (
    <NightSheet title={hasStarted(night) ? 'End it for everyone?' : 'Call it off for everyone?'} detail={endWords(night, you)} onClose={onClose}>
      <div className="space-y-2">
        {problem ? <p role="alert" className="text-sm text-destructive">{problem}</p> : null}
        <Button type="button" variant="destructive" className="w-full" onClick={onEnd} disabled={busy}>{hasStarted(night) ? 'End it for everyone' : 'Call it off'}</Button>
        {mayMean
          ? <Button type="button" variant="outline" className="w-full" onClick={onCantMakeIt} disabled={busy}>It’s only me: I can’t make it</Button>
          : <Button type="button" variant="outline" className="w-full" onClick={onClose} disabled={busy}>Keep it</Button>}
      </div>
    </NightSheet>
  )
}
