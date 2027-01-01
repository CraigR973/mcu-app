import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { Clapperboard, Popcorn, Sofa } from 'lucide-react'
import { Link, NavLink, useNavigate } from 'react-router'
import type { MovieNightSession } from '@mcu/shared/movie-night'

import { AtTheCinema } from '@/components/cinemas/AtTheCinema'
import { PastTrips, useCinemaTrips } from '@/components/cinemas/CinemaTrips'
import { TripCard } from '@/components/cinemas/TripCard'
import { NightCard } from '@/components/movie-night/NightCard'
import { StartNight } from '@/components/movie-night/StartNight'
import { Watchlists } from '@/components/watchlists/Watchlists'
import { Button } from '@/components/ui/button'
import { Fold } from '@/components/ui/fold'
import { PageHeader } from '@/components/ui/page-header'
import { StatePanel } from '@/components/ui/state-panel'
import { useAuth } from '@/context/auth'
import { ApiError } from '@/lib/api'
import { CINEMA_VIEW_PATH } from '@/lib/cinemas'
import { fetchMovieNights, fetchWatchlists, joinMovieNight } from '@/lib/movie-night-api'
import { comingUp, openRow, pastNights, pastRow } from '@/lib/night-rows'
import { queryErrorMessage, useAnswered } from '@/lib/query-state'
import { useCinemaFilmsQuery } from '@/lib/release-queries'
import { cn } from '@/lib/utils'

const VIEW_LINK = 'touch-target inline-flex min-h-11 items-center justify-center gap-2 rounded-md px-3 text-sm font-semibold transition-colors'

/** AC4: Movie night is two views, at home and at the cinema. Links, so each view has its own
 *  address: the cinema view is the old Cinemas page, and `/cinemas` comes here. */
function Views() {
  return (
    <nav aria-label="Movie night views" className="grid grid-cols-2 gap-1 rounded-lg bg-muted p-1">
      <NavLink to="/movie-night" end className={({ isActive }) => cn(VIEW_LINK, isActive ? 'bg-background text-foreground shadow-sm' : 'text-muted-foreground hover:text-foreground')}>
        <Sofa className="h-4 w-4" aria-hidden />At home
      </NavLink>
      <NavLink to={CINEMA_VIEW_PATH} className={({ isActive }) => cn(VIEW_LINK, isActive ? 'bg-background text-foreground shadow-sm' : 'text-muted-foreground hover:text-foreground')}>
        <Clapperboard className="h-4 w-4" aria-hidden />At the cinema
      </NavLink>
    </nav>
  )
}

/** §8.3 — start a movie night, or join one somebody sent you; since AC4, or go to the cinema. */
export default function MovieNightPage({ view = 'home' }: { view?: 'home' | 'cinema' }) {
  return (
    <div className="page-shell-narrow space-y-6">
      <PageHeader
        eyebrow="Pick a film together"
        title="Movie night"
        description={view === 'cinema'
          ? 'What is on at your cinemas, film by film, with every showing a tap away.'
          : 'Plan a night, add films to its list, and upvote the ones you fancy.'}
      />
      <Views />
      {view === 'cinema' ? <CinemaView /> : <AtHome />}
    </div>
  )
}

/**
 * AR1 (#449): the cinema view opens on the reader's trips and ends with the past ones; "At home"
 * is movie nights only. Each is drawn only when it has a trip, and a failed read says so.
 *
 * #482: from the top down, as "At home" is (#481). The programme was drawn at once, and the trips
 * then arrived above it; the past trips moved as the programme did.
 */
function CinemaView() {
  const trips = useCinemaTrips()
  const programme = useCinemaFilmsQuery()
  const tripsIn = useAnswered(trips)
  const programmeIn = useAnswered(programme)

  if (!tripsIn) return <StatePanel compact tone="loading" title="Getting your cinema trips" />
  const upcoming = trips.data?.upcoming ?? []
  return (
    <>
      {upcoming.length > 0 ? (
        <section aria-labelledby="your-trips" className="space-y-2">
          <h2 id="your-trips" className="section-heading">Your trips</h2>
          <ul aria-labelledby="your-trips" className="archive-panel divide-y divide-border px-4">
            {upcoming.map((trip) => <li key={trip.id}><TripCard trip={trip} /></li>)}
          </ul>
        </section>
      ) : null}
      {!trips.data
        ? <StatePanel compact tone="error" title="Cinema trips unavailable" description={queryErrorMessage(trips.error, 'Could not load your cinema trips.')} />
        : null}
      <AtTheCinema programme={programme} />
      {programmeIn ? <PastTrips trips={trips.data?.past ?? []} /> : null}
    </>
  )
}

/** Past nights shown before "Show all". */
const PAST_SHOWN = 5

/**
 * Nights coming up, a way to plan one, the reader's watchlists and past nights (AU2, #475).
 *
 * #481: from the top down, each part is drawn once what is above it has answered. "Plan a night" was
 * drawn at once, and the nights then arrived above it: a tap in that instant missed, or opened a night.
 */
function AtHome() {
  const { profile } = useAuth()
  const navigate = useNavigate()
  const you = profile?.id
  const [planning, setPlanning] = useState(false)
  const sessions = useQuery({ queryKey: ['movie-nights'], queryFn: fetchMovieNights, refetchOnMount: 'always' })
  const watchlists = useQuery({ queryKey: ['watchlists'], queryFn: fetchWatchlists, refetchOnMount: 'always' })
  const nightsIn = useAnswered(sessions)
  const listsIn = useAnswered(watchlists)

  if (!nightsIn) return <StatePanel compact tone="loading" title="Getting your movie nights" />
  const nights = sessions.data?.items ?? []
  const upcoming = comingUp(nights)
  return (
    <>
      {!sessions.data ? (
        <StatePanel
          compact
          tone="error"
          title="Your movie nights could not be loaded"
          description={queryErrorMessage(sessions.error, 'Try again in a moment.')}
          action={<Button type="button" size="sm" variant="outline" disabled={sessions.isFetching} onClick={() => void sessions.refetch()}>Try again</Button>}
        />
      ) : null}
      {upcoming.length > 0 ? (
        <section aria-labelledby="coming-up" className="space-y-2">
          <h2 id="coming-up" className="section-heading">Coming up</h2>
          <ul aria-labelledby="coming-up" className="archive-panel divide-y divide-border px-4">
            {upcoming.map((night) => <li key={night.id}><NightCard id={night.id} row={openRow(night, you)} /></li>)}
          </ul>
        </section>
      ) : null}

      <div className="space-y-2">
        <Button type="button" variant="outline" className="w-full" aria-expanded={planning} onClick={() => setPlanning(!planning)}>
          <Popcorn aria-hidden /> Plan a night
        </Button>
        {planning ? <div className="archive-panel p-4"><StartNight people={sessions.data?.people} onStarted={(night) => navigate(`/movie-night/${night.id}`)} /></div> : null}
      </div>

      {listsIn ? (
        <>
          <Watchlists watchlists={watchlists} />
          <PastNights nights={nights} you={you} />
        </>
      ) : <StatePanel compact tone="loading" title="Getting your watchlists" />}
    </>
  )
}

/** Past nights by the film they came to, the latest first; those that came to none are folded. */
function PastNights({ nights, you }: { nights: MovieNightSession[]; you: string | undefined }) {
  const [all, setAll] = useState(false)
  const { withFilm, without } = pastNights(nights)
  const shown = all ? withFilm : withFilm.slice(0, PAST_SHOWN)
  const card = (night: MovieNightSession) => <li key={night.id}><NightCard id={night.id} row={pastRow(night, you)} /></li>
  return (
    <>
      {withFilm.length > 0 ? (
        <section aria-labelledby="past-nights" className="space-y-2">
          <h2 id="past-nights" className="section-heading">Past nights</h2>
          <div className="archive-panel px-4">
            <ul aria-labelledby="past-nights" className="divide-y divide-border">{shown.map(card)}</ul>
            {withFilm.length > shown.length ? (
              <button type="button" onClick={() => setAll(true)} className="flex min-h-12 w-full items-center border-t border-border text-sm font-semibold text-primary hover:underline">Show all {withFilm.length}</button>
            ) : null}
          </div>
        </section>
      ) : null}
      {without.length > 0 ? <Fold title={`Nights with no film (${String(without.length)})`} label="Nights with no film">{without.map(card)}</Fold> : null}
    </>
  )
}

/** §8.3's acceptance — *"second user joins via URL"*. */
export function MovieNightJoinPage() {
  const navigate = useNavigate()
  const token = window.location.pathname.split('/').pop() ?? ''
  const join = useQuery({
    queryKey: ['movie-night-join', token],
    queryFn: async () => {
      const session = await joinMovieNight(token)
      navigate(`/movie-night/${session.id}`, { replace: true })
      return session
    },
    // Joining is a write. Retrying it on a failure would be retrying a write, and the
    // failure here is almost always "that invite is not valid" — which retrying cannot fix.
    retry: false,
  })

  // Somebody on it opens it as it ended. To anybody else the link did work, once (AL3, #422).
  const over = join.error instanceof ApiError && join.error.status === 410

  return (
    <div className="page-shell-narrow flex min-h-[60dvh] items-center justify-center">
      {join.isPending ? (
        <StatePanel compact tone="loading" title="Joining the movie night" />
      ) : over ? (
        <StatePanel
          compact
          tone="empty"
          title="That movie night is over"
          description="The link worked until it ended. You can start one of your own."
          action={<Button asChild><Link to="/movie-night">Start a movie night</Link></Button>}
        />
      ) : join.isError ? (
        <StatePanel
          compact
          tone="error"
          title="Invite unavailable"
          description={queryErrorMessage(join.error, 'That invite is not valid.')}
          action={(
            <Button asChild variant="outline">
              <Link to="/movie-night">Start your own instead</Link>
            </Button>
          )}
        />
      ) : null}
    </div>
  )
}
