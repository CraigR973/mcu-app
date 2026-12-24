import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { ChevronRight, Clapperboard, Popcorn } from 'lucide-react'
import type { NextTrip } from '@mcu/shared'
import { Link } from 'react-router'

import { StaleCinemasLine } from '@/components/cinemas/StaleCinemasLine'
import { PosterCard, ShelfRow } from '@/components/dashboard/Shelf'
import { useAuth } from '@/context/auth'
import { fetchCinemaFilms, fetchNeedsYou } from '@/lib/api'
import { tripOnTop, tripPath, tripStripLine } from '@/lib/cinema-trips'
import { CINEMA_VIEW_PATH, cinemaFilmPath, runBadge, shortVenueName, staleCinemasLine } from '@/lib/cinemas'
import { cinemaStrip, type HomeLineup } from '@/lib/home-films'

/**
 * Home's "At the cinema" — AC4: a poster strip of this week's films, where AB7 had a line of
 * text. It shares At the cinema's read, so opening the view after Home costs nothing more. Since
 * AF3 (#372) the week's older films lead, and the row ends with a way to all of them.
 *
 * Until the cinemas' films have posters — before AC3's morning matching, or when the read fails —
 * it is the way in that it was. Either way the way in is a link called "At the cinema", held
 * back by AB7's guard while Home's first layout is arriving.
 *
 * Since AR1 (#449) the next cinema trip heads it, as one line, unless it has Home's top slot (the
 * day before and on the day). Read from Needs you's answer, which Home has already asked for.
 */
export function CinemaStrip({ lineup, settled, homeLayoutPending }: { lineup: HomeLineup; settled: boolean; homeLayoutPending: boolean }) {
  const { profile } = useAuth()
  const [now] = useState(Date.now)
  const query = useQuery({ queryKey: ['cinema-films', profile?.id], queryFn: fetchCinemaFilms, enabled: Boolean(profile) })
  const needsYou = useQuery({ queryKey: ['needs-you', profile?.id], queryFn: fetchNeedsYou, enabled: Boolean(profile) })
  const nextTrip = needsYou.data?.nextTrip ?? null
  const trip = nextTrip && !tripOnTop(nextTrip, needsYou.data?.nextScreening ?? null, now) ? nextTrip : null
  const films = settled ? cinemaStrip(lineup, query.data, now) : []
  const venues = new Map((query.data?.venues ?? []).map((venue) => [venue.id, venue]))
  const hold = (event: React.MouseEvent) => {
    if (homeLayoutPending) event.preventDefault()
  }

  if (films.length === 0) {
    const way = (
      <Link
        to={CINEMA_VIEW_PATH}
        aria-disabled={homeLayoutPending || undefined}
        onClick={hold}
        className={`archive-panel flex items-center gap-3 p-4 transition-colors ${homeLayoutPending ? 'opacity-60' : 'hover:bg-muted'}`}
        aria-label="At the cinema"
      >
        <span aria-hidden className="flex size-10 shrink-0 items-center justify-center rounded-full bg-primary/15 text-primary">
          <Popcorn className="size-5" />
        </span>
        <span className="min-w-0 flex-1">
          <span className="block font-display text-base font-semibold">At the cinema</span>
          <span className="mt-0.5 block text-xs text-muted-foreground">What&apos;s showing this week at your cinemas.</span>
        </span>
        <ChevronRight aria-hidden className="size-4 shrink-0 text-muted-foreground" />
      </Link>
    )
    // AG3: with no film to show, the way in still says which cinemas were not read.
    const unread = staleCinemasLine(query.data?.venues ?? [], now)
    if (!unread && !trip) return way
    return (
      <div className="space-y-2">
        {trip ? <TripLine trip={trip} /> : null}
        {way}
        {unread ? <StaleCinemasLine venues={query.data?.venues ?? []} now={now} compact /> : null}
      </div>
    )
  }

  return (
    <section aria-labelledby="home-cinema" className="space-y-3">
      <div className="min-w-0">
        <h2 id="home-cinema" className="section-heading text-lg">
          <Link
            to={CINEMA_VIEW_PATH}
            aria-disabled={homeLayoutPending || undefined}
            onClick={hold}
            className="inline-flex min-h-11 items-center gap-2 hover:text-primary"
          >
            <Popcorn className="h-5 w-5 shrink-0 text-primary" aria-hidden />
            At the cinema
            <ChevronRight className="h-4 w-4 text-muted-foreground" aria-hidden />
          </Link>
        </h2>
        <p className="-mt-1 text-xs leading-5 text-muted-foreground">This week at your cinemas.</p>
        {/* AG3 (CT52-01): Home's strip says which cinemas were not read, as At the cinema does. */}
        <StaleCinemasLine venues={query.data?.venues ?? []} now={now} compact className="mt-1" />
      </div>
      {trip ? <TripLine trip={trip} /> : null}
      <ShelfRow label="This week at the cinema">
        {films.map(({ card, run, runReason, venueIds }) => {
          const venue = venueIds.length === 1 ? venues.get(venueIds[0]) : undefined
          const where = venue ? shortVenueName(venue) : `${String(venueIds.length)} cinemas`
          const badge = runBadge(run, runReason)
          return (
            <PosterCard
              key={card.key}
              to={cinemaFilmPath(card.key)}
              title={card.title}
              posterPath={card.posterPath}
              detail={<>{badge ? <span className="block">{badge}</span> : null}<span className="block">{where}</span></>}
              disabled={homeLayoutPending}
            />
          )
        })}
        {/* AF3 (#372): the rest of the week is a tap away, at the end of the row. */}
        <li className="w-24 shrink-0 snap-start sm:w-28">
          <Link
            to={CINEMA_VIEW_PATH}
            aria-disabled={homeLayoutPending || undefined}
            onClick={hold}
            aria-label="See all films at the cinema"
            className="group flex aspect-[2/3] w-full flex-col items-center justify-center gap-1 rounded-md border border-dashed border-border bg-card p-2 text-center text-xs font-semibold text-primary transition-colors hover:border-primary/50 hover:bg-muted"
          >
            <ChevronRight className="h-5 w-5" aria-hidden />
            See all films
          </Link>
        </li>
      </ShelfRow>
    </section>
  )
}

/** AR1 (#449): "Your trip: Wild Horse Nine · Mon 9 Nov 20:10 · ODEON Glasgow Quay", opening it. */
function TripLine({ trip }: { trip: NextTrip }) {
  const line = tripStripLine(trip)
  return (
    <Link
      to={tripPath(trip.tripId)}
      aria-label={`Your trip: ${line}`}
      className="touch-target flex min-h-11 items-center gap-2 rounded-md border border-border bg-card px-3 py-2 text-sm text-foreground hover:border-primary/40 hover:text-primary"
    >
      <Clapperboard aria-hidden className="size-4 shrink-0 text-primary" />
      {/* Two lines at most, so the day, time and cinema still show on a 375 px phone. */}
      <span className="line-clamp-2 min-w-0 flex-1">
        <span className="font-semibold">Your trip:</span> {line}
      </span>
      <ChevronRight aria-hidden className="size-4 shrink-0 text-muted-foreground" />
    </Link>
  )
}
