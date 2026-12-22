import { useEffect, useRef, useState, type ReactNode } from 'react'
import { useMutation, useMutationState, useQueryClient } from '@tanstack/react-query'
import { ArrowLeft, Check, Plus } from 'lucide-react'
import { Link, useParams } from 'react-router'
import type { MovieNightCandidate, MovieNightCandidateList, MovieNightMatch, MovieNightSession } from '@mcu/shared/movie-night'

import { AddFilmSheet, type FilmToAdd } from '@/components/movie-night/AddFilmSheet'
import { EndSheet, MoveSheet, NightFoot, PlannedLine } from '@/components/movie-night/ChangeNight'
import { EndedFilm } from '@/components/movie-night/EndedFilm'
import { WhichFilm } from '@/components/movie-night/WhichFilm'
import { AddedSince, ClosestFilms, WaitingFor, YourPicks } from '@/components/movie-night/FinishedPicking'
import { MatchCard } from '@/components/movie-night/MatchCard'
import { NightFilms } from '@/components/movie-night/NightFilms'
import { NotOpenedNote } from '@/components/movie-night/NightNote'
import { AskSheet, NightPeople, UntoldSheet } from '@/components/movie-night/NightPeople'
import { SettledFilm } from '@/components/movie-night/SettledFilm'
import { Button } from '@/components/ui/button'
import { StatePanel } from '@/components/ui/state-panel'
import { useAuth } from '@/context/auth'
import { castMovieNightVote, endMovieNight, finishPicking, moveMovieNight, sayCantMakeIt, settleMovieNight } from '@/lib/movie-night-api'
import { useLuckyDeck } from '@/lib/lucky-deck'
import { addFilmToNight, putNight } from '@/lib/movie-nights'
import { useNight } from '@/lib/night-live'
import { addedSince, agreedOn, andMore, askedFor, canTurnOn, finishedLine, hasFinished, howItWorks, lapsedLine, nightStage, notOpened, wasCalledOff, whenWords } from '@/lib/night-stage'
import { filmOf, filmRowId, matchKey, nightTitle, whatToDo, whoPicked } from '@/lib/night-words'
import { listState, queryErrorMessage } from '@/lib/query-state'
import { untold } from '@/lib/told'

interface PickTap {
  suggestionId: string
  liked: boolean
}

/** A night and its reader have a page of their own: another night's match, picks and dealt films
 *  do not carry over when a notification opens it over this one. */
export default function MovieNightSessionPage() {
  const { id = '' } = useParams()
  const { profile } = useAuth()
  return <Night key={`${profile?.id ?? ''}:${id}`} id={id} you={profile?.id} />
}

/** In view however far down the list is, above the phone's tab bar. The bar is shorter than the
 *  room kept for it, more so for a member, who has no Add tab: the strip under this one hides the
 *  list that showed in between. */
function Dock({ children }: { children: ReactNode }) {
  return (
    <div className="sticky bottom-0 z-10 -mx-4 space-y-2 border-t border-border bg-background px-4 py-2 after:absolute after:inset-x-0 after:top-full after:h-8 after:bg-background sm:-mx-6 sm:px-6 lg:after:hidden">
      {children}
    </div>
  )
}

/**
 * §8.4 — a movie night. **It opens on its films** (AL2, #422): who is in, one line of what to do,
 * then the list. Asking somebody and adding a film are each a sheet.
 *
 * Since AL4 it is one screen at a time, by where the night has got to (`nightStage`): picking,
 * finished, what everyone agreed on, what came closest, the film settled on. Whatever moves it on,
 * on this phone or another, the new screen starts at its top.
 *
 * Since AL5 it can be moved to another time, and asks before it ends for everyone; once it is over
 * it asks whether they watched the film, and nothing is logged until somebody says so.
 *
 * **Nobody's picks are shown while anyone is choosing** (#157, #186). The event stream says only
 * that something happened, and the list shows each person their own alone.
 */
function Night({ id, you }: { id: string; you: string | undefined }) {
  const queryClient = useQueryClient()
  const top = useRef<HTMLDivElement>(null)
  const heading = useRef<HTMLHeadingElement>(null)
  const [sheet, setSheet] = useState<'add' | 'ask' | 'move' | 'end' | { untold: string } | null>(null)
  const [problem, setProblem] = useState<string | null>(null)
  const [added, setAdded] = useState<{ suggestionId: string; note: string } | null>(null)
  const deck = useLuckyDeck({ sessionId: id })
  const [lastAdded, setLastAdded] = useState<string | null>(null)
  // "Keep picking" sets what was agreed on aside, until there is another: the film that was showing,
  // then the rest. Kept beside the night for a few minutes, so looking at a film's page and coming
  // back does not bring the match up again.
  const keptKey = ['movie-night-kept', you, id]
  const [kept, setKept] = useState<ReadonlySet<string>>(() => new Set(queryClient.getQueryData<string[]>(keptKey)))
  // Which of the films agreed on is being shown. It stays while it is still agreed on: another
  // arriving must not change what "Watch this tonight" is about to settle.
  const [shown, setShown] = useState<string | null>(null)

  const { session, films, outOfTouch } = useNight(id)

  const nightKey = ['movie-night', id]
  const filmsKey = ['movie-night-candidates', id]
  const picksKey = ['movie-night-pick', id]
  // One change at a time, in the order they were tapped: a film picked and taken back in a hurry
  // ends up as it was last left, and "I'm done" goes after the picks it is about.
  const inOrder = { id: picksKey.join(':') }

  const night = session.data
  const me = night?.people.find((person) => person.id === you)
  const agreed = night ? agreedOn(night) : []
  const stage = night ? nightStage(night, you, kept) : null
  const headline = agreed.find((film) => matchKey(film) === shown) ?? agreed.find((film) => !kept.has(matchKey(film)))
    ?? agreed.find((film) => matchKey(film) === [...kept][0]) ?? agreed[0]
  const others = agreed.filter((film) => film !== headline)

  const pick = useMutation({
    mutationKey: picksKey,
    scope: inOrder,
    mutationFn: ({ suggestionId, liked }: PickTap) => castMovieNightVote(id, suggestionId, liked),
    onMutate: () => {
      setProblem(null)
      setAdded(null)
    },
    onSuccess: ({ match }, { suggestionId, liked }) => {
      queryClient.setQueryData<MovieNightCandidateList>(filmsKey, (list) =>
        list && { ...list, items: list.items.map((item) => (item.suggestionId === suggestionId ? { ...item, myVote: liked } : item)) },
      )
      // A list that was already on its way was read before this pick: ask for it again.
      if (queryClient.isFetching({ queryKey: filmsKey }) > 0) void queryClient.invalidateQueries({ queryKey: filmsKey })
      if (match) {
        // The one this pick completed, with whatever was agreed on before it.
        queryClient.setQueryData<MovieNightSession>(nightKey, (now) =>
          now && { ...now, match, matches: [match, ...agreedOn(now).filter((film) => matchKey(film) !== matchKey(match))] })
      } else if (agreed.some((film) => film.suggestionId === suggestionId)) {
        // Taken back, so it is agreed on no longer.
        void queryClient.invalidateQueries({ queryKey: nightKey })
      }
    },
    onError: (cause) => refused(cause, 'That pick was not saved. Try again.'),
  })
  // A pick shows the moment it is tapped, over whatever the list last said; one that is not saved
  // goes back to what it was.
  const tapped = useMutationState({
    filters: { mutationKey: picksKey, status: 'pending' },
    select: (mutation) => mutation.state.variables as PickTap,
  })
  const cards = (films.data?.items ?? []).map((card) => {
    const last = tapped.filter((tap) => tap.suggestionId === card.suggestionId).at(-1)
    return last ? { ...card, myVote: last.liked } : card
  })
  const picks = cards.filter((card) => card.myVote === true)
  const togglePick = (card: MovieNightCandidate) => pick.mutate({ suggestionId: card.suggestionId, liked: card.myVote !== true })

  const add = useMutation({
    mutationFn: ({ input }: FilmToAdd) => addFilmToNight(queryClient, id, input),
    onSuccess: (list, { title, input }) => {
      const card = list.items.find((item) => item.suggestionId === list.addedId)
      setLastAdded(input.movieId ?? null)
      setProblem(null)
      setAdded(card
        ? {
            suggestionId: card.suggestionId,
            note: card.suggestedById && card.suggestedById !== you
              ? `${title} was already ${card.suggestedBy ?? 'somebody'}’s idea. It’s your pick now too.`
              : `${title} is at the top of everyone’s list.`,
          }
        : null)
      setSheet(null)
    },
  })

  // Finishing, dropping out, settling, moving and ending: each is answered with the whole night.
  const change = useMutation({
    scope: inOrder,
    mutationFn: (run: () => Promise<MovieNightSession>) => run(),
    onMutate: () => {
      setProblem(null)
      setAdded(null)
    },
    onSuccess: (updated) => putNight(queryClient, updated),
    onError: (cause) => refused(cause, 'That was not saved. Try again.'),
  })
  const busy = change.isPending

  /** Most refusals are about a night that has moved on since it was drawn: show it as it is. */
  function refused(cause: unknown, fallback: string) {
    setProblem(queryErrorMessage(cause, fallback))
    void queryClient.invalidateQueries({ queryKey: nightKey })
  }

  function setAside(ids: string[]) {
    queryClient.setQueryData(keptKey, ids)
    setKept(new Set(ids))
    setShown(null)
  }

  /** Back to the match, on the film the line at the top was naming. */
  function seeMatch() {
    setAside([])
    setShown(headline ? matchKey(headline) : null)
  }

  function keepPicking(film: MovieNightMatch) {
    setAside([film, ...others].map(matchKey))
    if (!hasFinished(me)) return
    // Picking again is not being finished. Shown at once, so the list does not wait for it.
    queryClient.setQueryData<MovieNightSession>(nightKey, (now) =>
      now && { ...now, people: now.people.map((person) => (person.id === you ? { ...person, doneAt: null } : person)) })
    change.mutate(() => finishPicking(id, false))
  }

  function finish() {
    // With a film already agreed on, finishing is done looking for another: back to the match.
    if (agreed.length > 0) seeMatch()
    change.mutate(() => finishPicking(id, true))
  }

  function settleOn(film: MovieNightMatch) {
    // Only an answer from before AL4 has no card to settle on, and a newer one is on its way.
    if (film.suggestionId === null) return
    change.mutate(() => settleMovieNight(id, film.suggestionId))
  }

  const cantMakeIt = (cant: boolean) => change.mutate(() => sayCantMakeIt(id, cant))
  const closeSheet = () => setSheet(null)
  const move = (plannedStart: string) => change.mutate(() => moveMovieNight(id, plannedStart), { onSuccess: closeSheet })

  /** A sheet opens with nothing to say about what was tried before it. */
  function openSheet(which: 'move' | 'end') {
    setProblem(null)
    setSheet(which)
  }

  // Whatever moved the night on, its new screen is seen from the top, with nothing left open over
  // it: the list may have been scrolled a long way down. The button that was tapped has gone, so
  // the heading takes the focus. The sheet goes in the same step, as it keeps the focus to itself.
  const view = stage && `${stage}${me?.cantMakeIt ? ' out' : ''}`
  const [seen, setSeen] = useState(view)
  if (seen !== view) {
    setSeen(view)
    if (seen !== null) setSheet(null)
  }
  const was = useRef(view)
  useEffect(() => {
    const before = was.current
    was.current = view
    if (view === null || before === null || before === view) return
    top.current?.scrollIntoView?.({ block: 'start' })
    heading.current?.focus({ preventScroll: true })
  }, [view])
  const showing = stage === 'match' && headline ? matchKey(headline) : null
  useEffect(() => {
    if (showing) setShown(showing)
  }, [showing])
  const addedRow = added?.suggestionId
  useEffect(() => {
    if (addedRow) document.getElementById(filmRowId(addedRow))?.scrollIntoView?.({ block: 'center' })
  }, [addedRow])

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

  if (session.fetchStatus === 'paused' && session.data === undefined) {
    return (
      <div className="page-shell-narrow">
        <StatePanel tone="offline" title="This movie night needs the network" description="Reconnect to open it." />
      </div>
    )
  }

  // Once there is a list it stays, whatever becomes of reading it again.
  const filmsState = films.data ? (cards.length > 0 ? 'ready' : 'empty') : listState(films, true)
  // Read from the night each time: it goes by itself once they have been told, have opened it, or
  // can't make it.
  const missed = typeof sheet === 'object' ? night?.people.find((person) => person.id === sheet?.untold && !person.cantMakeIt && untold(person.told)) : undefined
  // Whoever was asked reads who is asking, and can say no as easily as they can finish. A night
  // from before AL4 does not say who started it.
  const asked = Boolean(night?.startedById) && night?.startedById !== you

  function openAdd() {
    add.reset()
    // One is ready when the sheet opens. A film just added gives way to the next.
    if (!deck.started || (deck.film && deck.film.id === lastAdded)) deck.deal()
    setSheet('add')
  }

  // Moving and ending say in their own sheet why they were refused.
  const problemLine = problem && sheet !== 'move' && sheet !== 'end' ? <p role="alert" className="text-sm text-destructive">{problem}</p> : null
  const behind = night?.status === 'open' && outOfTouch ? <p role="status" className="mt-2 text-sm text-warning">Live updates have dropped. Your picks still count.</p> : null
  const lapsedWords = night ? lapsedLine(night, you) : null
  const lapsed = lapsedWords ? <p role="status" className="mt-2 text-sm">{lapsedWords}</p> : null
  const addButton = <Button type="button" variant="outline" className="w-full" onClick={openAdd}><Plus aria-hidden /> Add a film</Button>
  // Last on every screen while it is open. "Can't make it" is in the bar instead for whoever was
  // asked and is picking, and "Move it" beside the planned time where one is shown.
  const started = Boolean(night) && night?.startedById === you
  const onMove = started ? () => openSheet('move') : undefined
  const onEnd = started || !me?.cantMakeIt ? () => openSheet('end') : undefined
  const foot = ({ cant = true, time = false }: { cant?: boolean; time?: boolean } = {}) => (
    <NightFoot busy={busy} onCantMakeIt={cant ? () => cantMakeIt(true) : undefined} onMove={time && night?.plannedStart ? undefined : onMove} onEnd={onEnd} />
  )
  const pickMore = <Button type="button" variant="outline" className="w-full" onClick={() => change.mutate(() => finishPicking(id, false))} disabled={busy}>Pick more</Button>
  const title = (words: string) => <h1 ref={heading} tabIndex={-1} className="font-display text-xl font-semibold leading-tight focus:outline-none">{words}</h1>

  const list = (
    <>
      <div className="mt-2.5">
        {filmsState === 'loading' ? (
          <StatePanel tone="loading" title="Getting the films" />
        ) : filmsState === 'offline' ? (
          <StatePanel tone="offline" title="The films need the network" description="Reconnect to see them." />
        ) : filmsState === 'error' ? (
          <StatePanel tone="error" title="The films could not be loaded" description={queryErrorMessage(films.error, 'Try again in a moment.')} />
        ) : filmsState === 'empty' ? (
          <StatePanel tone="empty" title="No films yet" description="Nothing on the shelf fits what this night asked for. Add a film to start it off." />
        ) : (
          <NightFilms cards={cards} you={you} readOnly={night?.status !== 'open'} onToggle={togglePick} />
        )}
      </div>
      {stage === 'choosing' ? <div className="mt-3 space-y-1">{asked ? addButton : null}{foot({ cant: !asked, time: true })}</div> : null}
      <p className="py-3 text-xs text-muted-foreground">Information courtesy of <a href="https://www.imdb.com" target="_blank" rel="noreferrer" className="underline">IMDb</a>. Used with permission.</p>
    </>
  )

  function screen(night: MovieNightSession) {
    const people = (
      <div className="mt-3">
        <NightPeople
          night={night}
          you={you}
          yourPicks={films.data ? picks.length : (me?.added ?? 0)}
          onAsk={() => setSheet('ask')}
          onUntold={(person) => setSheet({ untold: person.id })}
        />
      </div>
    )
    const unopened = notOpened(night, you)
    const watched = (updated: MovieNightSession) => void putNight(queryClient, updated)
    const since = addedSince(night, cards, me)

    if (stage === 'settled' && night.settled) {
      return (
        <SettledFilm
          night={night}
          settled={night.settled}
          you={you}
          busy={busy}
          headingRef={heading}
          onWatched={watched}
          onChooseAnother={() => change.mutate(() => settleMovieNight(id, null))}
          onAsk={() => setSheet('ask')}
          onCantMakeIt={cantMakeIt}
          onMove={onMove}
          onEnd={onEnd}
        />
      )
    }
    if (stage === 'match' && headline) {
      return (
        <>
          <MatchCard
            film={headline}
            others={others}
            who={whoPicked(night, you)}
            settleLabel={`Watch this ${whenWords(night)}`}
            note={unopened.length > 0 ? <NotOpenedNote night={night} people={unopened} /> : null}
            busy={busy}
            headingRef={heading}
            onSettle={() => settleOn(headline)}
            onKeepPicking={() => keepPicking(headline)}
            onShow={(film) => setShown(matchKey(film))}
          />
          <div className="mt-3 pb-4">{foot()}</div>
        </>
      )
    }
    if (stage === 'out') {
      return (
        <header>
          {title(`You can’t make it ${whenWords(night)}`)}
          <p className="mt-1 text-sm text-muted-foreground">The others can see that. Your picks are kept, and count again if you can.</p>
          <Button type="button" className="mt-4 w-full" onClick={() => cantMakeIt(false)} disabled={busy}>I can make it after all</Button>
          {people}
          {started ? <div className="mt-3">{foot({ cant: false })}</div> : null}
        </header>
      )
    }
    if (stage === 'closest') {
      const closest = night.closest ?? []
      return (
        <>
          <header>
            {title('No match yet')}
            <p className="mt-1 text-sm text-muted-foreground">
              {closest.length > 0 ? 'Everyone’s done, and no film has everyone’s pick. These came closest.' : 'Everyone’s done, and nobody picked a film.'}
            </p>
          </header>
          {behind}
          {lapsed}
          <div className="mt-3 space-y-5 pb-4">
            <ClosestFilms closest={closest} you={you} when={whenWords(night)} busy={busy} onSettle={settleOn} />
            <AddedSince cards={since} you={you} onToggle={togglePick} />
            <NotOpenedNote night={night} people={unopened} />
            {people}
            {foot()}
          </div>
          <Dock><div className="grid grid-cols-2 gap-2">{addButton}{pickMore}</div></Dock>
        </>
      )
    }
    if (stage === 'done') {
      return (
        <>
          <header>
            <div className="rounded-lg border border-success/40 bg-success/10 p-4">
              <h1 ref={heading} tabIndex={-1} className="flex items-center gap-2 text-base font-semibold text-success focus:outline-none">
                <Check className="size-5 shrink-0" aria-hidden />That’s you done
              </h1>
              <p className="mt-1 text-sm">
                {finishedLine(picks.length, night.notToldBecause)}
                {canTurnOn(night.notToldBecause) && picks.length > 0 ? <> <Link to="/settings?tab=notifications" className="font-semibold underline underline-offset-2">Turn them on</Link></> : null}
              </p>
            </div>
            {people}
          </header>
          {behind}
          {lapsed}
          <div className="mt-3 space-y-5 pb-4">
            <WaitingFor night={night} you={you} busy={busy} onCarryOn={(person) => change.mutate(() => finishPicking(id, true, person.id))} />
            <AddedSince cards={since} you={you} onToggle={togglePick} />
            <YourPicks cards={picks.filter((card) => !since.includes(card))} />
            {foot()}
          </div>
          <Dock>{pickMore}</Dock>
        </>
      )
    }
    if (stage === 'over') {
      const film = filmOf(night)
      // AO1 (#434): nobody settled, and it could have been more than one film, or none matched.
      const choices = night.watched?.choices ?? []
      const choosing = choices.length > 1 || (choices.length === 1 && !film)
      return (
        <>
          {choosing ? (
            <div className="mb-4"><WhichFilm night={night} you={you} onWatched={watched} /></div>
          ) : film ? <div className="mb-4"><EndedFilm night={night} film={film} you={you} onWatched={watched} /></div> : null}
          <header>
            {title(nightTitle(night, you))}
            <PlannedLine night={night} className="mt-0.5" />
            <p className="mt-0.5 text-sm text-muted-foreground">Movie night · {wasCalledOff(night) ? 'this one was called off' : 'this one has ended'}</p>
            {people}
          </header>
          {list}
        </>
      )
    }
    return (
      <>
        {headline ? (
          // Agreed on, and set aside by "Keep picking": one line back to it.
          <button type="button" onClick={seeMatch} className="mb-3 flex min-h-11 w-full items-center gap-2 rounded-lg border border-success/40 bg-success/10 px-3 text-left text-sm hover:bg-success/15">
            <Check className="h-4 w-4 shrink-0 text-success" aria-hidden />
            <span className="min-w-0 flex-1">You matched on <span className="font-semibold">{andMore([headline, ...others].map((film) => film.title))}</span></span>
            <span className="font-semibold text-success">{agreed.length > 1 ? 'See them' : 'See it'}</span>
          </button>
        ) : null}
        <header>
          {title(askedFor(night, you) ?? nightTitle(night, you))}
          <PlannedLine night={night} onMove={onMove} className="mt-0.5" />
          {people}
          {filmsState === 'ready' ? <p className="mt-2 text-sm leading-5 text-muted-foreground">{asked ? howItWorks(night) : whatToDo(night, cards)}</p> : null}
        </header>
        {behind}
        {lapsed}
        {list}
        <Dock>
          {problemLine}
          {added ? <p role="status" className="text-sm text-success">{added.note}</p> : null}
          <div className="grid grid-cols-2 gap-2">
            {asked ? <Button type="button" variant="outline" className="w-full" onClick={() => cantMakeIt(true)} disabled={busy}>Can’t make it</Button> : addButton}
            <Button type="button" className="w-full" onClick={finish} disabled={busy}>
              I’m done{picks.length > 0 ? <span><span aria-hidden>· </span>{picks.length}<span className="sr-only"> picked</span></span> : null}
            </Button>
          </div>
        </Dock>
      </>
    )
  }

  return (
    <div ref={top} className="mx-auto flex max-w-md flex-col px-4 pt-4 sm:px-6 lg:pb-8 lg:pt-6">
      {/* A desktop back link: on a phone the top bar has one (Batch T3). */}
      <Link to="/movie-night" className="hidden min-h-11 items-center gap-2 text-sm font-semibold text-muted-foreground hover:text-foreground lg:inline-flex">
        <ArrowLeft className="h-4 w-4" aria-hidden /> All movie nights
      </Link>
      {problemLine && stage !== 'choosing' ? <div className="mb-3">{problemLine}</div> : null}

      {night ? screen(night) : list}

      {night && sheet === 'ask' ? <AskSheet night={night} onClose={closeSheet} /> : null}
      {night && missed ? <UntoldSheet night={night} person={missed} onClose={closeSheet} /> : null}
      {night && sheet === 'move' ? <MoveSheet night={night} you={you} busy={busy} problem={problem} onMove={move} onClose={closeSheet} /> : null}
      {night && sheet === 'end' ? (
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
      {sheet === 'add' ? (
        <AddFilmSheet
          deck={deck}
          adding={add.isPending ? (add.variables?.title ?? null) : null}
          error={add.isError ? queryErrorMessage(add.error, 'That film could not be added. Try again.') : null}
          onAdd={(film) => add.mutate(film)}
          onClose={closeSheet}
        />
      ) : null}
    </div>
  )
}
