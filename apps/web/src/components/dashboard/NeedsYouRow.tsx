import { useId, useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { CalendarHeart, ChevronRight, Clapperboard, ListChecks, Popcorn } from 'lucide-react'
import { Link } from 'react-router'
import type { CinemaTrip, NextScreening, NextTrip, NightInProgress } from '@mcu/shared'
import type { MovieNightSession } from '@mcu/shared/movie-night'

import { StatePanel } from '@/components/ui/state-panel'
import { useAuth } from '@/context/auth'
import { fetchAttention, fetchNeedsYou } from '@/lib/api'
import { attentionRows } from '@/lib/attention'
import { stillAsking, useDidYouWatch } from '@/lib/did-you-watch'
import { listState, queryErrorMessage } from '@/lib/query-state'
import { byWhose, fromTheApp, needsYouRows, type NeedsYouRowData } from '@/lib/needs-you'
import { useNightInvites } from '@/lib/night-invites'
import { nextTripWords, ticketsStatus, tripOnTop, tripPath } from '@/lib/cinema-trips'
import { progressWords } from '@/lib/night-words'
import { NeedsYouList } from './NeedsYouList'
import { formatLondonDateTime } from '@/lib/utils'

/** How many items the row shows before it points at Needs you for the rest. */
const SHOWN = 5

/**
 * What Home shows — AF1 (#372): five of the people's items, as before, and every one of Craig's
 * app rows on top of them, as Needs attention showed them all. So nothing that has stopped is
 * left to "See all", and the app's rows never push the other keeper's items off Home.
 */
function shownOnHome(rows: NeedsYouRowData[]): NeedsYouRowData[] {
  const kept = new Set(rows.filter((row) => !fromTheApp(row)).slice(0, SHOWN).map((row) => row.key))
  return rows.filter((row) => fromTheApp(row) || kept.has(row.key))
}

/** AC2: the person's next planned screening, beside what needs them, from the same read. */
function NextScreeningCard({ screening }: { screening: NextScreening }) {
  const company = screening.withNames.length > 0 ? `with ${screening.withNames.join(' and ')}` : 'just you so far'
  return (
    <Link
      to={`/movie-night/${screening.sessionId}`}
      className="archive-panel flex min-h-14 items-center gap-3 p-4 text-foreground hover:text-primary"
    >
      <span aria-hidden className="flex size-10 shrink-0 items-center justify-center rounded-full bg-primary/15 text-primary">
        <CalendarHeart className="size-5" />
      </span>
      <span className="min-w-0 flex-1">
        <span className="metadata-label block">Next movie night</span>
        <span className="mt-0.5 block font-display text-base font-semibold">{formatLondonDateTime(screening.plannedStart)}</span>
        <span className="block text-xs text-muted-foreground">
          {company}{screening.matchTitle ? ` · ${screening.settled ? 'the film is' : "it's a match:"} ${screening.matchTitle}` : ''}
        </span>
      </span>
      <ChevronRight aria-hidden className="size-4 shrink-0 text-muted-foreground" />
    </Link>
  )
}

/** AL3 (#422): an open night you started or have opened, until it ends. With more than one, the
 *  newest, and the way to the rest. */
function NightInProgressCard({ night }: { night: NightInProgress }) {
  const words = progressWords(night)
  return (
    <div>
      <Link
        to={`/movie-night/${night.sessionId}`}
        className="archive-panel flex min-h-14 items-center gap-3 p-4 text-foreground hover:text-primary"
      >
        <span aria-hidden className="flex size-10 shrink-0 items-center justify-center rounded-full bg-primary/15 text-primary">
          <Popcorn className="size-5" />
        </span>
        <span className="min-w-0 flex-1">
          <span className="metadata-label block">Movie night in progress</span>
          <span className="mt-0.5 block font-display text-base font-semibold">{words.title}</span>
          <span className="block text-xs text-muted-foreground">{words.detail}</span>
        </span>
        <ChevronRight aria-hidden className="size-4 shrink-0 text-muted-foreground" />
      </Link>
      {night.others > 0 ? (
        <Link to="/movie-night" className="touch-target mt-1 inline-flex min-h-11 items-center px-1 text-sm font-medium text-primary underline-offset-2 hover:underline">
          {night.others === 1 ? 'One more is in progress' : `${String(night.others)} more are in progress`}
        </Link>
      ) : null}
    </div>
  )
}

/** AC5 (#345, decision 7): the next cinema trip, in the same slot, when it is sooner than the
 *  next planned screening. Read from the same answer, so Home makes no new request. Since AR1
 *  (#449) only the day before and on the day; otherwise it heads Home's "At the cinema". */
function NextTripCard({ trip }: { trip: NextTrip }) {
  const words = nextTripWords(trip)
  const status = useId()
  return (
    <Link
      to={tripPath(trip.tripId)}
      aria-label={words.sentence}
      aria-describedby={status}
      className="archive-panel flex min-h-14 items-center gap-3 p-4 text-foreground hover:text-primary"
    >
      <span aria-hidden className="flex size-10 shrink-0 items-center justify-center rounded-full bg-primary/15 text-primary">
        <Clapperboard className="size-5" />
      </span>
      <span className="min-w-0 flex-1">
        <span className="metadata-label block">Next cinema trip</span>
        <span className="mt-0.5 block font-display text-base font-semibold">{trip.filmTitle}</span>
        <span className="block text-xs text-muted-foreground">{words.detail}</span>
        {/* AN1 (#430) */}
        <span id={status} className="block text-xs text-muted-foreground">{ticketsStatus(trip.ticketsBooked, trip.peopleGoing)}</span>
      </span>
      <ChevronRight aria-hidden className="size-4 shrink-0 text-muted-foreground" />
    </Link>
  )
}

/**
 * AC1 (#335): what the person signed in can act on now, at the top of Home, for everyone.
 *
 * The API decides who sees what from the loan rows on every read, so a disc confirmed shelved
 * leaves everyone's row at once. Hidden while it loads and when there is nothing to do; a
 * failed or offline read says so, because a hidden row would read as "nothing needs you".
 * Craig's operational problems stay his alone (AF1 below). Since AC2 the
 * next planned screening sits with it, from the same read (#337). Since AC5 cinema trips come
 * first, soonest showing first, and the next trip takes the slot when it is sooner (#345).
 * Since AE8 the people who keep the shelves see each other's items too, each saying whose it is,
 * their own first; five show here and Needs you lists every one (#355). Since AF1 (#372) Craig's
 * "Needs attention" is part of it: the app's problems as rows labelled App after his own items,
 * and the lines sent to him, from the attention read Home already makes. Mark never asks for it.
 * Since AL3 (#422) a movie night they were asked to is the first of their items until they open
 * it, and the one in progress has a card above what is next. Since AL5 the morning after a settled
 * night asks whether they watched it. Since AR1 (#449) the next trip has the slot only the day
 * before and on the day.
 */
export function NeedsYouRow() {
  const { profile } = useAuth()
  const admin = profile?.role === 'admin'
  const [now] = useState(Date.now)
  const query = useQuery({
    queryKey: ['needs-you', profile?.id],
    queryFn: fetchNeedsYou,
    enabled: Boolean(profile),
  })
  // The same key as Home's own read, so this asks for nothing more. A failed read leaves the App
  // rows out, as it hid Needs attention: Home's other rows say when the archive is unreachable.
  const attention = useQuery({ queryKey: ['attention'], queryFn: fetchAttention, enabled: admin })
  const app = admin && attention.data ? attentionRows(attention.data, profile?.id) : []
  const items = query.data?.items ?? []
  const trips = query.data?.trips ?? []
  const reviews = query.data?.reviews ?? []
  const screening = query.data?.nextScreening ?? null
  const nextTrip = query.data?.nextTrip ?? null
  // AR1 (#449): a trip further off is a line in Home's "At the cinema", not a card here.
  const topTrip = tripOnTop(nextTrip, screening, now) ? nextTrip : null
  const { invites: nightInvites, answered } = useNightInvites(query.data?.nightInvites)
  const { watches: didYouWatch, onWatched, onTripWatched } = useDidYouWatch(query.data?.didYouWatch, profile?.id, query.data?.tripDidYouWatch)
  const inProgress = query.data?.nightInProgress ?? null
  const nothing = [items, trips, reviews, nightInvites, didYouWatch].every((list) => list.length === 0) && [screening, topTrip, inProgress].every((next) => next === null)
  const state = listState(query, nothing)
  if (!profile || state === 'loading') return null
  if (state === 'empty' && byWhose(app).yours.length === 0) return null
  if (state === 'offline' || state === 'error') {
    const panel = state === 'offline'
      ? <StatePanel compact tone="offline" title="What needs you is not cached here" description="Reconnect to see which discs are waiting on you." />
      : (
        <StatePanel
          compact
          tone="error"
          title="Could not check what needs you"
          description={queryErrorMessage(query.error, 'Could not load the discs waiting on you.')}
        />
      )
    // What has stopped still shows when only the other read failed.
    const mine = byWhose(app).yours
    return mine.length > 0 ? <div className="space-y-3">{panel}<NeedsYouCard rows={mine} onNightAnswered={answered} onWatched={onWatched} onTripWatched={onTripWatched} /></div> : panel
  }
  // AQ2 (#445): Home is what is on you; everyone's items are on the Needs you page.
  const rows = byWhose(needsYouRows({ items, trips, reviews, nightInvites, didYouWatch }, profile, app)).yours
  return (
    <div className="space-y-3">
      {rows.length > 0 ? <NeedsYouCard rows={rows} onNightAnswered={answered} onWatched={onWatched} onTripWatched={onTripWatched} /> : null}
      {inProgress ? <NightInProgressCard night={inProgress} /> : null}
      {topTrip
        ? <NextTripCard trip={topTrip} />
        : screening ? <NextScreeningCard screening={screening} /> : null}
    </div>
  )
}

function NeedsYouCard({ rows, onNightAnswered, onWatched, onTripWatched }: {
  rows: NeedsYouRowData[]
  onNightAnswered: (sessionId: string, cantMakeIt: boolean) => Promise<void>
  onWatched: (night: MovieNightSession) => void
  onTripWatched: (trip: CinemaTrip) => void
}) {
  const shown = shownOnHome(rows)
  // One just turned down, or just answered, is still in the list and no longer needs them.
  const waiting = rows.filter((row) => !row.night?.turnedDown && stillAsking(row.watch?.said)).length
  return (
    <section aria-labelledby="needs-you-heading" className="archive-panel p-4">
      <h2 id="needs-you-heading" className="flex items-center gap-2 font-display text-base font-semibold text-foreground">
        <ListChecks aria-hidden className="size-4 text-primary" />
        Needs you
        {/* The list already says how many; the count is for the eye. */}
        {waiting > 0 ? (
          <span aria-hidden className="rounded-full bg-primary/15 px-2 py-0.5 text-xs font-semibold text-primary">
            {waiting}
          </span>
        ) : null}
      </h2>
      <NeedsYouList rows={shown} onNightAnswered={onNightAnswered} onWatched={onWatched} onTripWatched={onTripWatched} className="mt-2" />
      {rows.length > shown.length ? (
        <Link to="/needs-you" className="mt-2 block text-sm font-medium text-primary underline-offset-2 hover:underline">
          See all {rows.length} on Needs you
        </Link>
      ) : null}
    </section>
  )
}
