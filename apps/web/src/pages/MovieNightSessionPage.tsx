import { useEffect, useRef, useState } from 'react'
import { useMutation, useQueryClient } from '@tanstack/react-query'
import { ArrowLeft } from 'lucide-react'
import { Link, useParams } from 'react-router'
import type { MovieNightSession } from '@mcu/shared/movie-night'

import { MovieList } from '@/components/movie-list/MovieList'
import { CopyNight } from '@/components/movie-night/CopyNight'
import { EndSheet, MoveSheet, NightFoot, PlannedLine } from '@/components/movie-night/ChangeNight'
import { EndedFilm } from '@/components/movie-night/EndedFilm'
import { AskSheet, NightPeople, UntoldSheet } from '@/components/movie-night/NightPeople'
import { SettledFilm } from '@/components/movie-night/SettledFilm'
import { Button } from '@/components/ui/button'
import { StatePanel } from '@/components/ui/state-panel'
import { useAuth } from '@/context/auth'
import { endMovieNight, moveMovieNight, sayCantMakeIt, settleMovieNight } from '@/lib/movie-night-api'
import { putNight } from '@/lib/movie-nights'
import { useNight } from '@/lib/night-live'
import { askedFor, nightStage, wasCalledOff, whenWords } from '@/lib/night-stage'
import { filmOf, nightTitle } from '@/lib/night-words'
import { closesThisMorning } from '@/lib/planned-time'
import { queryErrorMessage } from '@/lib/query-state'
import { untold } from '@/lib/told'

/** A night and its reader have a page of their own: what one night had open does not carry over
 *  when a notification opens another over it. */
export default function MovieNightSessionPage() {
  const { id = '' } = useParams()
  const { profile } = useAuth()
  return <Night key={`${profile?.id ?? ''}:${id}`} id={id} you={profile?.id} />
}

/**
 * §8.4 — a movie night: who is coming, when, and its own list ordered by their upvotes, any
 * film of which can be chosen (AU2, #475). One screen at a time, by where the night has got to
 * (`nightStage`); whatever moves it on, on this phone or another, the new screen starts at its top.
 */
function Night({ id, you }: { id: string; you: string | undefined }) {
  const queryClient = useQueryClient()
  const top = useRef<HTMLDivElement>(null)
  const heading = useRef<HTMLHeadingElement>(null)
  const [sheet, setSheet] = useState<'ask' | 'move' | 'end' | { untold: string } | null>(null)
  const [problem, setProblem] = useState<string | null>(null)
  const { session, outOfTouch } = useNight(id)
  const night = session.data
  const stage = night ? nightStage(night, you) : null

  // Dropping out, choosing, moving and ending: each is answered with the whole night.
  const change = useMutation({
    scope: { id: `movie-night:${id}` },
    mutationFn: (run: () => Promise<MovieNightSession>) => run(),
    onMutate: () => setProblem(null),
    onSuccess: (updated) => putNight(queryClient, updated),
    // Most refusals are about a night that has moved on since it was drawn: show it as it is.
    onError: (cause) => {
      setProblem(queryErrorMessage(cause, 'That was not saved. Try again.'))
      void queryClient.invalidateQueries({ queryKey: ['movie-night', id] })
    },
  })
  const busy = change.isPending
  const cantMakeIt = (cant: boolean) => change.mutate(() => sayCantMakeIt(id, cant))
  const closeSheet = () => setSheet(null)
  const move = (plannedStart: string) => change.mutate(() => moveMovieNight(id, plannedStart), { onSuccess: closeSheet })

  /** A sheet opens with nothing to say about what was tried before it. */
  function openSheet(which: 'move' | 'end') {
    setProblem(null)
    setSheet(which)
  }

  // Whatever moved the night on, its new screen is seen from the top, with nothing left open over
  // it. The button that was tapped has gone, so the heading takes the focus.
  const [seen, setSeen] = useState(stage)
  if (seen !== stage) {
    setSeen(stage)
    if (seen !== null) setSheet(null)
  }
  const was = useRef(stage)
  useEffect(() => {
    const before = was.current
    was.current = stage
    if (stage === null || before === null || before === stage) return
    top.current?.scrollIntoView?.({ block: 'start' })
    heading.current?.focus({ preventScroll: true })
  }, [stage])

  if (session.isError && !session.data) {
    return (
      <div className="page-shell-narrow">
        <StatePanel
          tone="error"
          title="This movie night could not be opened"
          description={queryErrorMessage(session.error, 'That movie night could not be loaded.')}
          action={(
            <Button asChild variant="outline">
              <Link to="/movie-night">Back to movie night</Link>
            </Button>
          )}
        />
      </div>
    )
  }

  if (!night) {
    return (
      <div className="page-shell-narrow">
        {session.fetchStatus === 'paused'
          ? <StatePanel tone="offline" title="This movie night needs the network" description="Reconnect to open it." />
          : <StatePanel tone="loading" title="Opening the movie night" />}
      </div>
    )
  }

  // Read from the night each time: it goes by itself once they have been told, have opened it, or
  // can't make it.
  const missed = typeof sheet === 'object' ? night.people.find((person) => person.id === sheet?.untold && !person.cantMakeIt && untold(person.told)) : undefined
  // Moving and ending say in their own sheet why they were refused.
  const problemLine = problem && sheet !== 'move' && sheet !== 'end' ? <p role="alert" className="mb-3 text-sm text-destructive">{problem}</p> : null
  const started = night.startedById === you
  const out = Boolean(night.people.find((person) => person.id === you)?.cantMakeIt)
  const onMove = started ? () => openSheet('move') : undefined
  const onEnd = started || !out ? () => openSheet('end') : undefined
  const people = (
    <div className="mt-3">
      <NightPeople night={night} you={you} onAsk={() => setSheet('ask')} onUntold={(person) => setSheet({ untold: person.id })} />
    </div>
  )
  const title = (words: string) => <h1 ref={heading} tabIndex={-1} className="font-display text-xl font-semibold leading-tight focus:outline-none">{words}</h1>

  function screen(night: MovieNightSession) {
    if (stage === 'settled' && night.settled) {
      return (
        <SettledFilm
          night={night}
          settled={night.settled}
          you={you}
          busy={busy}
          headingRef={heading}
          onChooseAnother={() => change.mutate(() => settleMovieNight(id, null))}
          onAsk={() => setSheet('ask')}
          onCantMakeIt={cantMakeIt}
          onMove={onMove}
          onEnd={onEnd}
        />
      )
    }
    if (stage === 'out') {
      return (
        <header>
          {title(`You can’t make it ${whenWords(night)}`)}
          <p className="mt-1 text-sm text-muted-foreground">The others can see that. Your upvotes stay on this night’s list.</p>
          <Button type="button" className="mt-4 w-full" onClick={() => cantMakeIt(false)} disabled={busy}>I can make it after all</Button>
          {people}
          {started ? <div className="mt-3"><NightFoot busy={busy} onMove={night.plannedStart ? undefined : onMove} onEnd={onEnd} /></div> : null}
        </header>
      )
    }
    if (stage === 'over') {
      const film = filmOf(night)
      return (
        <>
          {film ? <div className="mb-4"><EndedFilm film={film} /></div> : null}
          <header>
            {title(nightTitle(night, you))}
            <PlannedLine night={night} className="mt-0.5" />
            <p className="mt-0.5 text-sm text-muted-foreground">Movie night · {wasCalledOff(night) ? 'this one was called off' : 'this one has ended'}</p>
            {people}
          </header>
          <div className="mt-4 space-y-4 pb-4">
            <CopyNight night={night} you={you} />
            <MovieList on={{ nightId: night.id }} readOnly />
          </div>
        </>
      )
    }
    return (
      <>
        <header className="mb-4">
          {title(askedFor(night, you) ?? nightTitle(night, you))}
          <PlannedLine night={night} onMove={onMove} className="mt-0.5" />
          {people}
          <p className="mt-2 text-sm text-muted-foreground">Tap “Watch this” on the film you’ll put on.{closesThisMorning(night) ? ' This night closes at six this morning.' : ''}</p>
          {outOfTouch ? <p role="status" className="mt-2 text-sm text-warning">Live updates have dropped. The list still saves.</p> : null}
        </header>
        <MovieList
          on={{ nightId: night.id }}
          choose={{ label: `Watch this ${whenWords(night)}`, busy, onChoose: (filmId) => change.mutate(() => settleMovieNight(id, filmId)) }}
        />
        <div className="mt-4 pb-4">
          <NightFoot busy={busy} onCantMakeIt={() => cantMakeIt(true)} onMove={night.plannedStart ? undefined : onMove} onEnd={onEnd} />
        </div>
      </>
    )
  }

  return (
    <div ref={top} className="mx-auto flex max-w-md flex-col px-4 pt-4 sm:px-6 lg:pb-8 lg:pt-6">
      {/* A desktop back link: on a phone the top bar has one (Batch T3). */}
      <Link to="/movie-night" className="hidden min-h-11 items-center gap-2 text-sm font-semibold text-muted-foreground hover:text-foreground lg:inline-flex">
        <ArrowLeft className="h-4 w-4" aria-hidden /> All movie nights
      </Link>
      {problemLine}
      {screen(night)}

      {sheet === 'ask' ? <AskSheet night={night} onClose={closeSheet} /> : null}
      {missed ? <UntoldSheet night={night} person={missed} onClose={closeSheet} /> : null}
      {sheet === 'move' ? <MoveSheet night={night} you={you} busy={busy} problem={problem} onMove={move} onClose={closeSheet} /> : null}
      {sheet === 'end' ? (
        <EndSheet
          night={night}
          you={you}
          busy={busy}
          problem={problem}
          onEnd={() => change.mutate(() => endMovieNight(id), { onSuccess: closeSheet })}
          onCantMakeIt={() => change.mutate(() => sayCantMakeIt(id, true), { onSuccess: closeSheet })}
          onClose={closeSheet}
        />
      ) : null}
    </div>
  )
}
