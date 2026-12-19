import { useEffect, useRef, useState } from 'react'
import { useMutation, useMutationState, useQueryClient } from '@tanstack/react-query'
import { ArrowLeft, Check, Plus } from 'lucide-react'
import { Link, useParams } from 'react-router'
import type { MovieNightCandidateList, MovieNightSession } from '@mcu/shared/movie-night'

import { AddFilmSheet, type FilmToAdd } from '@/components/movie-night/AddFilmSheet'
import { MatchCard } from '@/components/movie-night/MatchCard'
import { NightFilms } from '@/components/movie-night/NightFilms'
import { AskSheet, NightPeople, UntoldSheet } from '@/components/movie-night/NightPeople'
import { Button } from '@/components/ui/button'
import { StatePanel } from '@/components/ui/state-panel'
import { useAuth } from '@/context/auth'
import { castMovieNightVote, logMovieNight } from '@/lib/movie-night-api'
import { useLuckyDeck } from '@/lib/lucky-deck'
import { addFilmToNight } from '@/lib/movie-nights'
import { useNight } from '@/lib/night-live'
import { filmRowId, matchKey, nightTitle, whatToDo, whoPicked } from '@/lib/night-words'
import { listState, queryErrorMessage } from '@/lib/query-state'
import { untold } from '@/lib/told'
import { formatLondonClock } from '@/lib/utils'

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

/**
 * §8.4 — a movie night. **It opens on its films** (AL2, #422): who is in, one line of what to do,
 * then the list, where the first film used to be off the bottom of a phone. Asking somebody and
 * adding a film are each a sheet. A match is the first thing on the page.
 *
 * **The other person's picks are never shown** (#157). The event stream says only that *a* pick
 * happened, and the list shows each person their own alone.
 */
function Night({ id, you }: { id: string; you: string | undefined }) {
  const queryClient = useQueryClient()
  const top = useRef<HTMLDivElement>(null)
  const [sheet, setSheet] = useState<'add' | 'ask' | { untold: string } | null>(null)
  // "Keep picking" sets this match aside, until a different one arrives.
  const [setAside, setSetAside] = useState<string | null>(null)
  const [problem, setProblem] = useState<string | null>(null)
  const [added, setAdded] = useState<{ suggestionId: string; note: string } | null>(null)
  const deck = useLuckyDeck({ sessionId: id })
  const [lastAdded, setLastAdded] = useState<string | null>(null)

  const { session, films, outOfTouch } = useNight(id)

  const filmsKey = ['movie-night-candidates', id]
  const picksKey = ['movie-night-pick', id]
  const pick = useMutation({
    mutationKey: picksKey,
    // One at a time, in the order they were tapped: a film picked and taken back in a hurry ends
    // up as it was last left.
    scope: { id: picksKey.join(':') },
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
      if (match) queryClient.setQueryData<MovieNightSession>(['movie-night', id], (night) => night && { ...night, match })
    },
    onError: (cause) => setProblem(queryErrorMessage(cause, 'That pick was not saved. Try again.')),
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

  const log = useMutation({
    mutationFn: () => logMovieNight(id),
    onSuccess: (updated) => queryClient.setQueryData(['movie-night', id], updated),
  })

  // The match the night remembers (Batch X12a), so one opened from the "It's a match" push shows
  // it, as does one this screen or the live stream has just been told of.
  const match = session.data?.match ?? null
  const current = match ? matchKey(match) : null
  const shown = match && current !== setAside ? match : null

  // Both bring what just happened into view: the list may have been scrolled a long way down.
  useEffect(() => {
    if (!current) return
    setSheet(null)
    top.current?.scrollIntoView?.({ block: 'start' })
  }, [current])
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

  const night = session.data
  const open = night?.status === 'open'
  // Once there is a list it stays, whatever becomes of reading it again.
  const filmsState = films.data ? (cards.length > 0 ? 'ready' : 'empty') : listState(films, true)
  // Read from the night each time: it goes by itself once they have been told, or have opened it.
  const missed = typeof sheet === 'object' ? night?.people.find((person) => person.id === sheet?.untold && untold(person.told)) : undefined

  function openAdd() {
    add.reset()
    // One is ready when the sheet opens. A film just added gives way to the next.
    if (!deck.started || (deck.film && deck.film.id === lastAdded)) deck.deal()
    setSheet('add')
  }

  return (
    <div ref={top} className="mx-auto flex max-w-md flex-col px-4 pt-4 sm:px-6 lg:pb-8 lg:pt-6">
      {/* A desktop back link: on a phone the top bar has one (Batch T3). */}
      <Link to="/movie-night" className="hidden min-h-11 items-center gap-2 text-sm font-semibold text-muted-foreground hover:text-foreground lg:inline-flex">
        <ArrowLeft className="h-4 w-4" aria-hidden /> All movie nights
      </Link>

      {night && shown ? (
        <div className="mb-4">
          <MatchCard
            match={shown}
            heading={open ? 'h1' : 'h2'}
            who={whoPicked(night, you)}
            logging={log.isPending}
            logError={log.isError ? queryErrorMessage(log.error, 'It could not be logged.') : null}
            onLog={() => log.mutate()}
            onKeepPicking={open ? () => setSetAside(current) : undefined}
          />
        </div>
      ) : night && match ? (
        <button type="button" onClick={() => setSetAside(null)} className="mb-3 flex min-h-11 w-full items-center gap-2 rounded-lg border border-success/40 bg-success/10 px-3 text-left text-sm hover:bg-success/15">
          <Check className="h-4 w-4 shrink-0 text-success" aria-hidden />
          <span className="min-w-0 flex-1">You matched on <span className="font-semibold">{match.title}</span></span>
          <span className="font-semibold text-success">See it</span>
        </button>
      ) : null}

      {/* An open night with a match is the match, until somebody keeps picking. */}
      {open && shown ? null : (
        <>
          {night ? (
            <header>
              <h1 className="font-display text-xl font-semibold leading-tight">{nightTitle(night, you)}</h1>
              {night.plannedStart ? <p className="mt-0.5 text-sm font-semibold">Planned for {formatLondonClock(night.plannedStart)}</p> : null}
              {open ? null : <p className="mt-0.5 text-sm text-muted-foreground">Movie night · this one has ended</p>}
              <div className="mt-3">
                <NightPeople
                  night={night}
                  you={you}
                  yourPicks={films.data ? cards.filter((card) => card.myVote === true).length : (night.people.find((person) => person.id === you)?.added ?? 0)}
                  onAsk={() => setSheet('ask')}
                  onUntold={(person) => setSheet({ untold: person.id })}
                />
              </div>
              {open && filmsState === 'ready' ? <p className="mt-2 text-sm leading-5 text-muted-foreground">{whatToDo(night, cards)}</p> : null}
            </header>
          ) : null}

          {open && outOfTouch ? <p role="status" className="mt-2 text-sm text-warning">Live updates have dropped. Your picks still count.</p> : null}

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
              <NightFilms cards={cards} you={you} readOnly={!open} onToggle={(card) => pick.mutate({ suggestionId: card.suggestionId, liked: card.myVote !== true })} />
            )}
          </div>
          <p className="py-3 text-xs text-muted-foreground">Information courtesy of <a href="https://www.imdb.com" target="_blank" rel="noreferrer" className="underline">IMDb</a>. Used with permission.</p>

          {open ? (
            // In view however far down the list is, above the phone's tab bar. The bar is shorter
            // than the room kept for it, more so for a member, who has no Add tab: the strip under
            // this one hides the list that showed in between.
            <div className="sticky bottom-0 z-10 -mx-4 space-y-2 border-t border-border bg-background px-4 py-2 after:absolute after:inset-x-0 after:top-full after:h-8 after:bg-background sm:-mx-6 sm:px-6 lg:after:hidden">
              {problem ? <p role="alert" className="text-sm text-destructive">{problem}</p> : null}
              {added ? <p role="status" className="text-sm text-success">{added.note}</p> : null}
              <Button type="button" variant="outline" className="w-full" onClick={openAdd}><Plus aria-hidden /> Add a film</Button>
            </div>
          ) : null}
        </>
      )}

      {night && sheet === 'ask' ? <AskSheet night={night} onClose={() => setSheet(null)} /> : null}
      {night && missed ? <UntoldSheet night={night} person={missed} onClose={() => setSheet(null)} /> : null}
      {sheet === 'add' ? (
        <AddFilmSheet
          deck={deck}
          adding={add.isPending ? (add.variables?.title ?? null) : null}
          error={add.isError ? queryErrorMessage(add.error, 'That film could not be added. Try again.') : null}
          onAdd={(film) => add.mutate(film)}
          onClose={() => setSheet(null)}
        />
      ) : null}
    </div>
  )
}
