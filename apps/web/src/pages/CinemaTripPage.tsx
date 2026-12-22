import { useEffect, useRef, useState, type ReactNode } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import type { CinemaTrip, CinemaTripInvitee } from '@mcu/shared'
import { AlertTriangle, ArrowLeft, CalendarClock, Check, Loader2, Ticket, UserPlus, X } from 'lucide-react'
import { Link, useParams } from 'react-router'

import { ShareTheLink } from '@/components/ShareTheLink'
import { PeoplePicker } from '@/components/cinemas/TripPickers'
import { TripSheet } from '@/components/cinemas/TripSheet'
import { TripWatched } from '@/components/cinemas/TripWatched'
import { Poster } from '@/components/movies/Poster'
import { Button } from '@/components/ui/button'
import { StatePanel } from '@/components/ui/state-panel'
import { useAuth } from '@/context/auth'
import { personPath } from '@/lib/people'
import { useGoBack } from '@/hooks/useGoBack'
import { useOnlineStatus } from '@/hooks/useOnlineStatus'
import { useProgrammeClock } from '@/hooks/useProgrammeClock'
import {
  ApiError,
  bookCinemaTripTickets,
  cancelCinemaTrip,
  fetchCinemaFilm,
  fetchCinemaTrip,
  fetchInvitablePeople,
  inviteToCinemaTrip,
  keepCinemaTripTime,
  moveCinemaTrip,
  replyToCinemaTrip,
  undoCinemaTripTickets,
} from '@/lib/api'
import { cinemaFilmPath, londonDate, showingBooking, showingScreen } from '@/lib/cinemas'
import {
  aroundShowing,
  cancelTicketsWarning,
  everyoneHasTicket,
  flagWords,
  moveTicketsWarning,
  oldTicketsLine,
  ticketAnswers,
  ticketChoices,
  ticketsLine,
  undoLabel,
  notToldYet,
  pickableTimes,
  REPLY_LABELS,
  shareTrip,
  TRIP_OFFLINE,
  tripErrorMessage,
  tripLine,
  tripTally,
  tripWhen,
  tripFormats,
  untoldOn,
} from '@/lib/cinema-trips'
import { queryErrorMessage } from '@/lib/query-state'
import { toldLine, untoldOnTrip } from '@/lib/told'
import { cn } from '@/lib/utils'

type Picker = 'anotherTime' | 'move' | 'invite' | 'cancel' | null

/** AN1 (#430): Check tickets was tapped for this time of this trip, so the page asks "Did you book?"
 *  when the reader comes back to it, even after the phone reloads the page. */
function checkedKey(trip: Pick<CinemaTrip, 'id' | 'revision'>): string {
  return `mcu.trip-tickets-checked:${trip.id}:${String(trip.revision)}`
}

function readChecked(key: string): boolean {
  try {
    return window.sessionStorage.getItem(key) === '1'
  } catch {
    return false
  }
}

function writeChecked(key: string, on: boolean) {
  try {
    if (on) window.sessionStorage.setItem(key, '1')
    else window.sessionStorage.removeItem(key)
  } catch {
    // A private window may refuse storage: the question still shows until the page is left.
  }
}

/**
 * One cinema trip — AC5 (#345 §6), behind sign-in and for the people on it only. The film, the
 * showing as the trip keeps it, the flag the live programme raises, the reader's own reply,
 * everyone's (the organiser first), and the organiser's controls. Every push about the trip opens
 * here. Since AL1 (#422) someone asked is asked first: Check tickets (while the live showing
 * carries a link, AB7's rule) is a plain link to them until they are going, then the main button.
 *
 * No page title is announced: the phone's top bar says "Cinema trip" (`titleForPath`) and the
 * film's name is the heading.
 */
export default function CinemaTripPage() {
  const { id = '' } = useParams()
  const { profile } = useAuth()
  const goBack = useGoBack('/movie-night')
  const query = useQuery({
    queryKey: ['cinema-trip', profile?.id, id],
    queryFn: () => fetchCinemaTrip(id),
    enabled: Boolean(profile) && Boolean(id),
    // A page left open refreshes when it comes back into view, and after each write.
    refetchOnWindowFocus: 'always',
    retry: (count, error) => !(error instanceof ApiError && error.status === 404) && count < 2,
  })
  const online = useOnlineStatus()
  const notFound = query.error instanceof ApiError && query.error.status === 404
  return (
    <div className="page-shell-narrow space-y-6">
      <button type="button" onClick={goBack} className="hidden min-h-11 items-center gap-2 text-sm font-semibold text-muted-foreground hover:text-foreground lg:inline-flex">
        <ArrowLeft className="h-4 w-4" aria-hidden /> Movie night
      </button>
      {!query.data && !query.isError ? <StatePanel tone={online ? 'loading' : 'offline'} title={online ? 'Loading the trip' : 'This trip needs a connection'} /> : null}
      {notFound ? (
        <StatePanel
          tone="empty"
          title="Trip not found"
          description="Only the people on a trip can open it."
          action={<Link to="/movie-night" className="font-semibold text-primary hover:underline">Go to Movie night</Link>}
        />
      ) : query.isError && !query.data ? (
        <StatePanel tone="error" title="The trip could not be loaded" description={queryErrorMessage(query.error, 'Try again when connected.')} />
      ) : null}
      {query.data ? <Trip trip={query.data} online={online} /> : null}
    </div>
  )
}

function Trip({ trip, online }: { trip: CinemaTrip; online: boolean }) {
  const { profile } = useAuth()
  const queryClient = useQueryClient()
  const [now, tick] = useProgrammeClock()
  const [picker, setPicker] = useState<Picker>(null)
  const [time, setTime] = useState<string | null>(null)
  const [chosen, setChosen] = useState<Set<string>>(new Set())
  const today = londonDate(now)
  const upcoming = trip.status === 'upcoming' && Date.parse(trip.showing.startsAtUtc) > now
  const organiser = trip.proposer.isYou
  const me = trip.invitees.find((person) => person.isYou) ?? null
  const choices = upcoming ? ticketChoices(trip) : null
  const allBooked = everyoneHasTicket(trip)
  const key = checkedKey(trip)
  const [checked, setCheckedState] = useState(() => readChecked(key))
  const setChecked = (on: boolean) => {
    writeChecked(key, on)
    setCheckedState(on)
  }

  const write = useMutation({
    mutationFn: (run: () => Promise<CinemaTrip>) => run(),
    onSuccess: (next) => {
      queryClient.setQueryData(['cinema-trip', profile?.id, trip.id], next)
      void queryClient.invalidateQueries({ queryKey: ['cinema-trips'] })
      void queryClient.invalidateQueries({ queryKey: ['needs-you'] })
      setPicker(null)
      setTime(null)
      setChosen(new Set())
    },
    // A refusal ("The trip has moved…") is about a screen out of date: show the trip as it is.
    onError: () => void queryClient.invalidateQueries({ queryKey: ['cinema-trip', profile?.id, trip.id] }),
  })
  const busy = write.isPending || !online
  const film = useQuery({
    queryKey: ['cinema-film', profile?.id, trip.filmKey],
    queryFn: () => fetchCinemaFilm(trip.filmKey),
    enabled: Boolean(profile) && (picker === 'anotherTime' || picker === 'move'),
    staleTime: 60_000,
  })
  // AE6 (#355): asked for the trip's film, so each person says whether they have seen it.
  const people = useQuery({
    queryKey: ['cinema-trip-people', profile?.id, trip.filmKey],
    queryFn: () => fetchInvitablePeople(trip.filmKey),
    enabled: Boolean(profile) && picker === 'invite',
  })

  const { live, venue, flag } = trip.showing
  const booking = upcoming && live && venue ? showingBooking(live, venue, now, online) : null
  const flagged = upcoming && flag ? flagWords(flag, trip.showing.venueName) : null
  const missed = notToldYet(trip)
  const details = [tripFormats(trip.showing.formats), trip.showing.screen ? showingScreen(trip.showing.screen) : null].filter(Boolean).join(' · ')
  // A row the cinema moved to another time is the proposer's to follow: leave it pickable.
  const exclude = flag === 'withdrawn' ? null : trip.showing.showingId
  const times = { days: film.data ? pickableTimes(film.data, now, exclude) : null, error: film.isError ? film.error : undefined }
  const sheet = {
    times, today, start: aroundShowing(trip.showing), selected: time, onSelect: setTime, ready: true, online,
    sending: write.isPending,
    error: write.isError ? { cause: write.error, fallback: 'That change could not be saved.' } : null,
    onClose: () => { write.reset(); setPicker(null) },
  }

  // The page may have sat open since it was drawn: check again as it is tapped.
  const tickets = (variant: 'default' | 'link') => (booking ? (
    <Button asChild variant={variant} className={variant === 'default' ? 'w-full sm:w-auto' : 'px-0'}>
      <a
        href={booking}
        target="_blank"
        rel="noopener noreferrer"
        referrerPolicy="no-referrer"
        onClick={(event) => {
          if (!live || !venue || !showingBooking(live, venue, Date.now(), online)) {
            event.preventDefault()
            tick()
            return
          }
          // Back on this page, it asks whether they booked (AN1).
          if (choices) setChecked(true)
        }}
      >
        {/* The cinema is named just above. Its whole name ran off both ends of the button (AL3). */}
        <Ticket aria-hidden />Check tickets<span className="sr-only"> at {trip.showing.venueName}</span>
      </a>
    </Button>
  ) : null)

  const book = (forEveryone: boolean) => {
    setChecked(false)
    write.mutate(() => bookCinemaTripTickets(trip.id, { revision: trip.revision, forEveryone }))
  }
  const undo = (answerId: string) => write.mutate(() => undoCinemaTripTickets(trip.id, { revision: trip.revision, answerId }))
  // Once everyone going has a ticket, Check tickets is a plain link (AN1).
  const mainTickets = tickets(allBooked ? 'link' : 'default')

  function open(next: Picker) {
    write.reset()
    setTime(null)
    setChosen(new Set())
    setPicker(picker === next ? null : next)
  }

  return (
    <article aria-label={trip.filmTitle} className="space-y-6">
      <header className="flex gap-4">
        <Poster path={trip.posterPath} title={trip.filmTitle} size="w185" eager className="h-40 w-[6.75rem] shrink-0 rounded-md border border-border" />
        <div className="min-w-0 space-y-1.5">
          <p className="page-kicker">{trip.status === 'cancelled' ? 'Cancelled trip' : trip.status === 'past' || !upcoming ? 'Past trip' : 'Cinema trip'}</p>
          <h1 className="font-display text-2xl font-semibold leading-tight text-foreground">{trip.filmTitle}</h1>
          <p className="text-sm font-semibold">{tripLine(trip.showing)}</p>
          {details ? <p className="text-xs text-muted-foreground">{details}</p> : null}
          <Link to={cinemaFilmPath(trip.filmKey)} className="list-link inline-flex min-h-11 items-center text-sm font-semibold text-primary hover:underline">
            Every showing of this film
          </Link>
        </div>
      </header>

      {trip.status === 'cancelled' ? (
        <p role="status" className="rounded-md border border-border bg-muted p-3 text-sm">
          {organiser ? 'You cancelled this trip.' : `${trip.proposer.displayName} cancelled this trip.`}
        </p>
      ) : !upcoming ? (
        <p role="status" className="rounded-md border border-border bg-muted p-3 text-sm">This showing has started.</p>
      ) : null}

      {trip.watched ? (
        <TripWatched trip={trip} you={profile?.id} onTrip={(next) => queryClient.setQueryData(['cinema-trip', profile?.id, trip.id], next)} />
      ) : null}

      {flagged ? (
        <div role="status" className="flex gap-2 rounded-md border border-warning/35 bg-warning/12 p-3 text-sm">
          <AlertTriangle className="mt-0.5 size-4 shrink-0 text-warning" aria-hidden />
          <span>{flagged.line}{organiser && flagged.ask ? ` ${flagged.ask}` : ''}</span>
        </div>
      ) : null}

      {checked && choices ? (
        <DidYouBook choices={choices} busy={busy} onBook={book} onNotYet={() => setChecked(false)} />
      ) : null}

      {me && upcoming ? (
        <YourReply
          trip={trip}
          me={me}
          busy={busy}
          onReply={(reply) => write.mutate(() => replyToCinemaTrip(trip.id, { revision: trip.revision, reply }))}
          onAnotherTime={() => open('anotherTime')}
          tickets={mainTickets}
        />
      ) : mainTickets}

      <section aria-labelledby="whos-going" className="space-y-2">
        <h2 id="whos-going" className="section-heading text-lg">Who’s going</h2>
        <p className="text-sm text-muted-foreground">
          {tripTally(trip)}
          {missed ? <span className="font-semibold text-warning"> · {missed}</span> : null}
        </p>
        <div className="archive-panel overflow-hidden">
        <ul className="divide-y divide-border">
          <li className="flex min-h-12 items-center justify-between gap-3 px-4 py-2 text-sm">
            {/* AE9 (#355): a name opens its person's page; your own opens You. */}
            <Link to={personPath(trip.proposer.profileId, trip.proposer.isYou ? trip.proposer.profileId : null)} className="font-semibold hover:text-primary hover:underline">{trip.proposer.displayName}{trip.proposer.isYou ? ' (you)' : ''}</Link>
            <span className="text-muted-foreground">Organising</span>
          </li>
          {trip.invitees.map((person) => (
            <Invitee
              key={person.profileId}
              person={person}
              now={now}
              actions={organiser && upcoming && person.reply === 'anotherTime' && person.suggestion ? (
                <div className="flex flex-wrap gap-2 pt-2">
                  <Button
                    type="button"
                    size="sm"
                    disabled={busy || person.suggestion.flag !== null || person.suggestion.showingId === null || Date.parse(person.suggestion.startsAtUtc) <= now}
                    onClick={() => {
                      const suggestion = person.suggestion
                      if (!suggestion?.showingId) return
                      const showingId = suggestion.showingId
                      write.mutate(() => moveCinemaTrip(trip.id, { revision: trip.revision, showingId, fromProfileId: person.profileId, fromReplyRevision: person.replyRevision }))
                    }}
                  >
                    <Check aria-hidden />Accept this time
                  </Button>
                  <Button
                    type="button"
                    size="sm"
                    variant="outline"
                    disabled={busy}
                    onClick={() => write.mutate(() => keepCinemaTripTime(trip.id, { profileId: person.profileId, replyRevision: person.replyRevision }))}
                  >
                    Keep this time
                  </Button>
                </div>
              ) : null}
            />
          ))}
        </ul>
        {trip.status !== 'cancelled' ? (
          <Tickets trip={trip} upcoming={upcoming} choices={checked ? null : choices} busy={busy} onBook={book} onUndo={undo} />
        ) : null}
        {/* AL3 (#422): nobody is waiting for a reply from somebody who was never asked. */}
        {organiser && missed ? (
          <div className="space-y-2 px-4 pb-4 text-xs text-muted-foreground">
            {untoldOn(trip).map((person) => person.told ? <p key={person.profileId}>{untoldOnTrip(person.told, person.displayName)}</p> : null)}
            <ShareTheLink share={() => shareTrip(trip)} />
          </div>
        ) : null}
        </div>
      </section>

      {me && upcoming && (me.reply === 'invited' || me.reply === 'anotherTime') ? tickets('link') : null}
      {picker === 'anotherTime' ? (
        <TripSheet
          {...sheet}
          title="What would suit you?"
          detail={`${trip.proposer.displayName} asked for ${tripWhen(trip.showing.startsAtUtc)}.`}
          action="Suggest this time"
          onSubmit={() => {
            if (time) write.mutate(() => replyToCinemaTrip(trip.id, { revision: trip.revision, reply: 'anotherTime', showingId: time }))
          }}
        />
      ) : null}
      {picker === 'move' ? (
        <TripSheet
          {...sheet}
          title="Move the trip"
          detail={[moveTicketsWarning(trip), `Now ${tripWhen(trip.showing.startsAtUtc)}. Everyone is asked again.`].filter(Boolean).join(' ')}
          action="Move the trip"
          onSubmit={() => {
            if (time) write.mutate(() => moveCinemaTrip(trip.id, { revision: trip.revision, showingId: time }))
          }}
        />
      ) : null}

      {organiser && upcoming ? (
        <section aria-labelledby="change-trip" className="space-y-3">
          <h2 id="change-trip" className="section-heading text-lg">Change the trip</h2>
          <div className="flex flex-wrap gap-2">
            <Button type="button" variant="outline" aria-haspopup="dialog" disabled={busy} onClick={() => open('move')}>
              <CalendarClock aria-hidden />Move to another time
            </Button>
            <Button type="button" variant={picker === 'invite' ? 'default' : 'outline'} aria-expanded={picker === 'invite'} disabled={busy} onClick={() => open('invite')}>
              <UserPlus aria-hidden />Invite more
            </Button>
            <Button type="button" variant="outline" aria-expanded={picker === 'cancel'} disabled={busy} onClick={() => open('cancel')}>
              <X aria-hidden />Cancel trip
            </Button>
          </div>
          {picker === 'invite' ? (
            <div className="space-y-3 rounded-md border border-border p-3">
              <h3 className="text-sm font-semibold">Invite more people</h3>
              {people.data ? (
                <PeoplePicker
                  people={people.data.people.filter((person) => !trip.invitees.some((invitee) => invitee.profileId === person.profileId))}
                  chosen={chosen}
                  onChange={setChosen}
                  disabled={busy}
                  seenKnown={people.data.seenKnown}
                />
              ) : people.isError ? (
                <p role="alert" className="text-sm text-destructive">{queryErrorMessage(people.error, 'Could not load who you can invite.')}</p>
              ) : (
                <p className="text-sm text-muted-foreground">Loading who you can invite…</p>
              )}
              <Button type="button" disabled={busy || chosen.size === 0} onClick={() => write.mutate(() => inviteToCinemaTrip(trip.id, [...chosen]))}>
                Send invitations
              </Button>
            </div>
          ) : null}
          {picker === 'cancel' ? (
            <div className="space-y-3 rounded-md border border-destructive/30 bg-destructive/10 p-3">
              <p className="text-sm font-semibold">Cancel this trip? Everyone still able to go is told.</p>
              {cancelTicketsWarning(trip) ? <p className="text-sm">{cancelTicketsWarning(trip)}</p> : null}
              <div className="flex flex-wrap gap-2">
                <Button type="button" variant="destructive" disabled={busy} onClick={() => write.mutate(() => cancelCinemaTrip(trip.id))}>
                  Cancel the trip
                </Button>
                <Button type="button" variant="outline" onClick={() => setPicker(null)}>Keep it</Button>
              </div>
            </div>
          ) : null}
        </section>
      ) : null}

      {upcoming && (me || organiser) ? (
        <div className="space-y-2" aria-live="polite">
          {!online ? <p role="status" className="text-sm font-semibold">{TRIP_OFFLINE}</p> : null}
          {write.isPending ? <p className="flex items-center gap-2 text-sm text-muted-foreground"><Loader2 className="size-4 animate-spin" aria-hidden />Saving…</p> : null}
          {write.isError && picker !== 'anotherTime' && picker !== 'move' ? (
            <p role="alert" className="rounded-md border border-destructive/30 bg-destructive/10 px-3 py-2 text-sm text-destructive">
              {tripErrorMessage(write.error, 'That change could not be saved.')}
            </p>
          ) : null}
        </div>
      ) : null}
    </article>
  )
}

/** AN1 (#430): back from Check tickets, the page leads with this. */
function DidYouBook({ choices, busy, onBook, onNotYet }: {
  choices: { forEveryone: boolean; justMine: boolean }
  busy: boolean
  onBook: (forEveryone: boolean) => void
  onNotYet: () => void
}) {
  const heading = useRef<HTMLHeadingElement>(null)
  useEffect(() => heading.current?.focus({ preventScroll: true }), [])
  return (
    <section aria-label="Did you book?" className="space-y-3 rounded-lg border border-primary/40 bg-primary/10 p-4">
      <h2 ref={heading} tabIndex={-1} className="section-heading focus:outline-none">Did you book?</h2>
      <div className="grid grid-cols-2 gap-2">
        {choices.forEveryone ? <Button type="button" className="col-span-2" disabled={busy} onClick={() => onBook(true)}>For everyone going</Button> : null}
        {choices.justMine ? <Button type="button" variant="outline" disabled={busy} onClick={() => onBook(false)}>Just mine</Button> : null}
        <Button type="button" variant="outline" disabled={busy} onClick={onNotYet}>Not yet</Button>
      </div>
    </section>
  )
}

/** AN1 (#430): who has a ticket, under Who’s going, for everyone on the trip. Offers the two
 *  answers to anybody going until everyone going has one; Undo is whoever said it. A ticket for a
 *  time the trip has moved from shows as for that time until taken back. */
function Tickets({ trip, upcoming, choices, busy, onBook, onUndo }: {
  trip: CinemaTrip
  upcoming: boolean
  choices: { forEveryone: boolean; justMine: boolean } | null
  busy: boolean
  onBook: (forEveryone: boolean) => void
  onUndo: (answerId: string) => void
}) {
  const answers = ticketAnswers(trip)
  const mine = upcoming ? answers.filter((answer) => answer.current && answer.saidByYou) : []
  const old = answers.filter((answer) => !answer.current)
  return (
    <div aria-label="Tickets" role="group" className="space-y-2 border-t border-border px-4 py-3 text-sm">
      <p className="flex items-center gap-2 font-semibold"><Ticket className="size-4 shrink-0 text-muted-foreground" aria-hidden />{ticketsLine(trip)}</p>
      {choices ? (
        <div className="flex flex-wrap gap-2">
          {choices.forEveryone ? <Button type="button" size="sm" variant="outline" disabled={busy} onClick={() => onBook(true)}>I booked for everyone going</Button> : null}
          {choices.justMine ? <Button type="button" size="sm" variant="outline" disabled={busy} onClick={() => onBook(false)}>I booked just mine</Button> : null}
        </div>
      ) : null}
      {mine.map((answer) => (
        <Button key={answer.answerId} type="button" size="sm" variant="link" className="h-auto px-0" disabled={busy} aria-label={undoLabel(answer)} onClick={() => onUndo(answer.answerId)}>
          Undo
        </Button>
      ))}
      {old.map((answer) => (
        <p key={answer.answerId} className="text-xs text-muted-foreground">
          {oldTicketsLine(answer)}
          {upcoming && answer.saidByYou ? (
            <> · <Button type="button" size="sm" variant="link" className="h-auto px-0 text-xs" disabled={busy} aria-label={`${undoLabel(answer)} for the old time`} onClick={() => onUndo(answer.answerId)}>Undo</Button></>
          ) : null}
        </p>
      ))}
    </div>
  )
}

function Invitee({ person, now, actions }: { person: CinemaTripInvitee; now: number; actions: ReactNode }) {
  const suggestion = person.reply === 'anotherTime' ? person.suggestion : null
  const told = person.told ?? null
  const label = told === null ? REPLY_LABELS[person.reply] : told.state === 'told' ? `${toldLine(told, now)}, no reply yet` : toldLine(told, now)
  return (
    <li className="px-4 py-2 text-sm">
      <div className="flex min-h-8 items-center justify-between gap-3">
        <Link to={personPath(person.profileId, person.isYou ? person.profileId : null)} className="font-semibold hover:text-primary hover:underline">{person.displayName}{person.isYou ? ' (you)' : ''}</Link>
        <span className={cn(
          'text-right',
          person.reply === 'going' ? 'font-semibold text-success' : told?.state === 'notTold' ? 'font-semibold text-warning' : 'text-muted-foreground',
        )}
        >
          {label}
        </span>
      </div>
      {suggestion ? (
        <p className="text-xs text-muted-foreground">
          Suggests {tripWhen(suggestion.startsAtUtc)}{tripFormats(suggestion.formats) ? ` ${tripFormats(suggestion.formats)}` : ''} · {suggestion.venueName}
          {suggestion.flag !== null || Date.parse(suggestion.startsAtUtc) <= now ? ' · no longer listed' : ''}
        </p>
      ) : null}
      {actions}
    </li>
  )
}

/** The reader's own answer, asked first and said plainly once given (AL1, #422). The three answers
 *  come back with "Change my answer". */
function YourReply({ trip, me, busy, onReply, onAnotherTime, tickets }: {
  trip: CinemaTrip
  me: CinemaTripInvitee
  busy: boolean
  onReply: (reply: 'going' | 'notGoing') => void
  onAnotherTime: () => void
  tickets: ReactNode
}) {
  const organiser = trip.proposer.displayName
  // Which answer is being changed: a new one, or a moved trip asking again, puts the question away.
  const answered = `${String(trip.revision)}:${String(me.replyRevision)}:${me.reply}`
  const [changing, setChanging] = useState<string | null>(null)
  const asking = me.reply === 'invited' || changing === answered
  const heading = useRef<HTMLHeadingElement>(null)
  const said = useRef(`${answered}:${String(asking)}`)
  // The button just pressed is gone, so the heading that replaces it takes the focus.
  useEffect(() => {
    const now = `${answered}:${String(asking)}`
    if (said.current === now) return
    said.current = now
    heading.current?.focus({ preventScroll: true })
  }, [answered, asking])

  if (asking) {
    return (
      <section aria-label="Your reply" className="space-y-3">
        <h2 ref={heading} tabIndex={-1} className="section-heading focus:outline-none">Can you make it?</h2>
        <div className="grid grid-cols-2 gap-2">
          <Button type="button" size="lg" className="col-span-2" aria-pressed={me.reply === 'going'} disabled={busy} onClick={() => onReply('going')}>I’m going</Button>
          <Button type="button" variant="outline" aria-pressed={me.reply === 'notGoing'} disabled={busy} onClick={() => onReply('notGoing')}>Can’t make it</Button>
          <Button type="button" variant="outline" aria-haspopup="dialog" disabled={busy} onClick={onAnotherTime}>Another time</Button>
        </div>
        {me.reply !== 'invited' ? <Button type="button" variant="link" className="px-0" onClick={() => setChanging(null)}>Keep my answer</Button> : null}
      </section>
    )
  }
  const suggestion = me.reply === 'anotherTime' ? me.suggestion : null
  return (
    <section aria-label="Your reply" className="space-y-3">
      <div className={cn('rounded-lg border p-4', me.reply === 'going' ? 'border-success/40 bg-success/10' : 'border-border bg-card')}>
        <h2 ref={heading} tabIndex={-1} className={cn('flex items-center gap-2 text-base font-semibold focus:outline-none', me.reply === 'going' && 'text-success')}>
          {me.reply === 'going' ? <><Check className="size-5 shrink-0" aria-hidden />You’re going</> : suggestion ? `You suggested ${tripWhen(suggestion.startsAtUtc)}` : 'You can’t make it'}
        </h2>
        <p className="mt-1 text-sm text-muted-foreground">
          {suggestion ? `${suggestion.venueName}. ${organiser} can accept it or keep the time.` : `${organiser} can see your answer.`}
        </p>
      </div>
      {me.reply === 'going' ? tickets : null}
      <Button type="button" variant="link" className="px-0" disabled={busy} onClick={() => setChanging(answered)}>Change my answer</Button>
    </section>
  )
}
