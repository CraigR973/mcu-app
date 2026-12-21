import type { CinemaTrip } from '@mcu/shared'
import { useId } from 'react'
import { AlertTriangle, ChevronRight } from 'lucide-react'
import { Link } from 'react-router'

import { Poster } from '@/components/movies/Poster'
import { flagWords, notToldYet, REPLY_LABELS, tripLine, tripPath, tripTally, tripTicketsStatus } from '@/lib/cinema-trips'

/** What the reader is to this trip, in a few words. */
function yours(trip: CinemaTrip): string {
  if (trip.status === 'cancelled') return 'Cancelled'
  if (trip.proposer.isYou) return 'You’re organising'
  return trip.yourReply ? `You: ${REPLY_LABELS[trip.yourReply]}` : ''
}

/**
 * One cinema trip as a card — AC5 (#345 §6): poster, film, "Mon 9 Nov · 20:10 · ODEON Glasgow
 * Quay", the reader's reply, "1 going · 1 no reply yet" and the flag, opening the trip's page.
 * Movie night lists these, and a film's page lists its own. Since AL3 (#422) it names anybody the
 * app has not told, and since AN1 (#430) whether tickets are booked.
 */
export function TripCard({ trip }: { trip: CinemaTrip }) {
  const flag = trip.showing.flag ? flagWords(trip.showing.flag, trip.showing.venueName).line : null
  const missed = notToldYet(trip)
  const status = useId()
  const upcoming = trip.status === 'upcoming'
  return (
    <Link
      to={tripPath(trip.id)}
      aria-label={`${trip.filmTitle}, ${tripLine(trip.showing)}`}
      aria-describedby={upcoming ? status : undefined}
      className="flex min-h-14 items-center gap-3 py-3 text-foreground hover:text-primary"
    >
      <Poster path={trip.posterPath} title={trip.filmTitle} size="w92" decorative className="h-16 w-11 shrink-0 rounded-sm border border-border" />
      <span className="min-w-0 flex-1 space-y-0.5">
        <span className="block font-display text-base font-semibold leading-tight">{trip.filmTitle}</span>
        <span className="block text-sm">{tripLine(trip.showing)}</span>
        <span className="block text-xs text-muted-foreground">
          {[yours(trip), trip.status === 'cancelled' ? null : tripTally(trip)].filter(Boolean).join(' · ')}
          {missed ? <span className="font-semibold text-warning"> · {missed}</span> : null}
        </span>
        {/* AN1 (#430): whether the people going have tickets, while the showing is to come. */}
        {upcoming ? <span id={status} className="block text-xs text-muted-foreground">{tripTicketsStatus(trip)}</span> : null}
        {flag ? (
          <span className="flex items-center gap-1 text-xs font-semibold text-warning">
            <AlertTriangle className="size-3.5 shrink-0" aria-hidden />{flag}
          </span>
        ) : null}
      </span>
      <ChevronRight aria-hidden className="size-4 shrink-0 text-muted-foreground" />
    </Link>
  )
}
