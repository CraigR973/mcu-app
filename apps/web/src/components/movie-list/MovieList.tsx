import { useRef, useState, type ReactNode } from 'react'
import { flushSync } from 'react-dom'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { ChevronDown, Loader2, Plus, ThumbsUp } from 'lucide-react'
import { Link } from 'react-router'
import type { MovieList as List, MovieListFilm, MovieListIdea, Watchlist } from '@mcu/shared/movie-night'

import { Poster } from '@/components/movies/Poster'
import SearchBar from '@/components/SearchBar'
import { Button } from '@/components/ui/button'
import { StatePanel } from '@/components/ui/state-panel'
import type { BeyondResult } from '@/lib/api'
import { addToMovieList, fetchMovieIdeas, fetchMovieList, fetchWatchlists, removeListFilm, upvoteListFilm, type FilmForNight, type ListOn } from '@/lib/movie-night-api'
import { listKey, putList } from '@/lib/movie-nights'
import { upvotedBy, yearAndRuntime } from '@/lib/night-words'
import { placeLabel } from '@/lib/place'
import { listState, queryErrorMessage } from '@/lib/query-state'

/** A film to add, and the title to say it by. */
interface FilmToAdd {
  title: string
  input: FilmForNight
}

/** A film with a page here goes on by its page; any other by its TMDB id, with its title and
 *  poster, as there is no row to read them from later. */
function fromBeyond(item: BeyondResult): FilmToAdd {
  return {
    title: item.title,
    input: item.movieId
      ? { movieId: item.movieId }
      : { tmdbId: item.tmdbId, title: item.title, year: item.year, posterPath: item.posterPath },
  }
}

function where(film: MovieListFilm): string {
  if (!film.owned) return 'Not on the shelf'
  const shelves = film.places.filter((place) => Boolean(place.location || place.section || place.shelf)).map(placeLabel)
  return shelves.length > 0 ? [...new Set(shelves)].join(', ') : 'On the shelf'
}

/**
 * A night's list or a watchlist — AU2 (#475). Any film can be added; adding one that is there
 * upvotes it. On a night it is ordered by who is coming, each film can be chosen, and the
 * reader's watchlists are there to add from. A copied film nobody has upvoted can be taken off.
 * A night that has ended is read only.
 */
export function MovieList({ on, choose, readOnly = false }: {
  on: ListOn
  /** On a night: what "Watch this" says and does. */
  choose?: { label: string; busy: boolean; onChoose: (filmId: string) => void }
  readOnly?: boolean
}) {
  const queryClient = useQueryClient()
  const onNight = 'nightId' in on
  const [said, setSaid] = useState<string | null>(null)
  const [removing, setRemoving] = useState<string | null>(null)
  const list = useQuery({
    queryKey: listKey(on),
    queryFn: () => fetchMovieList(on),
    refetchOnMount: 'always',
    refetchOnWindowFocus: 'always',
    // Others add and upvote while somebody is looking.
    refetchInterval: readOnly ? false : 60_000,
  })
  const add = useMutation({
    mutationFn: ({ input }: FilmToAdd) => addToMovieList(on, input),
    onMutate: () => setSaid(null),
    onSuccess: (updated: List, { title }) => {
      putList(queryClient, on, updated)
      setSaid(updated.alreadyThere ? `${title} was already on the list. It has your upvote.` : `${title} is on the list.`)
    },
  })
  const remove = useMutation({
    mutationFn: (id: string) => removeListFilm(id),
    onMutate: () => setSaid(null),
    onSuccess: (updated) => {
      setRemoving(null)
      putList(queryClient, on, updated)
    },
  })
  const vote = useMutation({
    mutationFn: ({ id, upvoted }: { id: string; upvoted: boolean }) => upvoteListFilm(id, upvoted),
    onMutate: () => setSaid(null),
    onSuccess: (updated) => putList(queryClient, on, updated),
  })

  // The search is behind a button that says what it does. Opened and focused in the tap itself,
  // or a phone does not bring up its keyboard.
  const [adding, setAdding] = useState(false)
  const search = useRef<HTMLDivElement>(null)
  function openSearch() {
    flushSync(() => setAdding(true))
    search.current?.querySelector('input')?.focus()
  }

  const state = listState(list, false)
  const films = list.data?.items ?? []
  const problem = add.isError
    ? queryErrorMessage(add.error, 'That film could not be added. Try again.')
    : vote.isError ? queryErrorMessage(vote.error, 'That upvote was not saved. Try again.')
      : remove.isError ? queryErrorMessage(remove.error, 'That film was not removed. Try again.') : null

  return (
    <div className="space-y-3">
      {readOnly ? null : (
      <section aria-label="Add a film" className="space-y-1.5">
        {adding ? (
          <div ref={search} className="space-y-1.5">
            <p className="text-sm text-muted-foreground">Any film, on the shelf or not. One that’s already there gets your upvote.</p>
            <SearchBar
              global={false}
              label="Search for a film to add"
              placeholder="Type a film’s name"
              onPickOwned={(item) => add.mutate({ title: item.title, input: { movieId: item.id } })}
              onPickBeyond={(item) => add.mutate(fromBeyond(item))}
            />
          </div>
        ) : (
          <Button type="button" className="min-h-12 w-full text-base" onClick={openSearch}>
            <Plus aria-hidden /> Add a film
          </Button>
        )}
        {/* Always there, so a screen reader hears what arrives in it. */}
        <div role="status" className="text-sm">
          {add.isPending ? (
            <p className="flex items-center gap-2 text-muted-foreground"><Loader2 className="h-4 w-4 animate-spin" aria-hidden />Adding {add.variables.title}</p>
          ) : said ? <p className="text-success">{said}</p> : null}
        </div>
        {problem ? <p role="alert" className="text-sm text-destructive">{problem}</p> : null}
      </section>
      )}

      <section aria-labelledby="the-list" className="space-y-2">
        <h2 id="the-list" className="section-heading text-lg">The list</h2>
        {onNight && !readOnly && films.length > 1 ? <p className="text-sm text-muted-foreground">Top of the list: what most of those coming have upvoted.</p> : null}
        {state === 'loading' ? (
          <StatePanel compact tone="loading" title="Getting the list" />
        ) : state === 'offline' ? (
          <StatePanel compact tone="offline" title="The list needs the network" description="Reconnect to see it." />
        ) : state === 'error' && !list.data ? (
          <StatePanel
            compact
            tone="error"
            title="The list could not be loaded"
            description={queryErrorMessage(list.error, 'Try again in a moment.')}
            action={<Button type="button" size="sm" variant="outline" onClick={() => void list.refetch()}>Try again</Button>}
          />
        ) : films.length === 0 ? (
          <StatePanel compact tone="empty" title={readOnly ? 'No films were listed' : 'Nothing on the list yet'} description={readOnly ? undefined : 'Add a film you fancy watching.'} />
        ) : (
          <ul aria-labelledby="the-list" className="archive-panel divide-y divide-border px-3">
            {films.map((film) => {
              const pending = vote.isPending && vote.variables.id === film.id
              const mine = pending ? vote.variables.upvoted : film.mine
              const count = film.upvotes.length + (mine === film.mine ? 0 : mine ? 1 : -1)
              const facts = yearAndRuntime(film)
              const name = <span className="block break-words text-[0.9375rem] font-semibold leading-tight">{film.title}</span>
              return (
                <li key={film.id} aria-label={film.title} className="py-2.5">
                  <div className="flex items-start gap-3">
                    <Poster path={film.posterPath} title={film.title} size="w92" decorative className="w-12 shrink-0 rounded-sm" />
                    <div className="min-w-0 flex-1">
                      {film.movieId ? <Link to={`/movies/${film.movieId}`} className="list-link block hover:underline">{name}</Link> : name}
                      <span className="mt-0.5 block text-xs tabular-nums text-muted-foreground">{[facts, where(film)].filter(Boolean).join(' · ')}</span>
                      <span className="mt-0.5 block text-xs font-semibold text-accent">{upvotedBy(film) || 'No upvotes yet'}</span>
                    </div>
                    {readOnly ? null : <button
                      type="button"
                      aria-pressed={mine}
                      aria-label={`Upvote ${film.title}, ${String(count)} so far`}
                      disabled={pending}
                      onClick={() => vote.mutate({ id: film.id, upvoted: !mine })}
                      className={`touch-target flex min-h-11 min-w-11 shrink-0 flex-col items-center justify-center gap-0.5 rounded-md border px-2 text-xs font-semibold tabular-nums ${mine ? 'border-primary bg-primary/10 text-primary' : 'border-input text-muted-foreground hover:bg-muted'}`}
                    >
                      <ThumbsUp className="h-4 w-4" aria-hidden />
                      <span aria-hidden>{count}</span>
                    </button>}
                  </div>
                  {choose ? (
                    <Button type="button" variant="outline" size="sm" className="mt-2 min-h-11 w-full" disabled={choose.busy} aria-label={`${choose.label}: ${film.title}`} onClick={() => choose.onChoose(film.id)}>
                      {choose.label}
                    </Button>
                  ) : null}
                  {/* On a night only a film that came with a copy has no upvotes; any other goes with
                      its last one (AV2, #479). */}
                  {!readOnly && (!onNight || film.upvotes.length === 0) ? (
                    <div className="mt-1 flex justify-end gap-2">
                      {removing === film.id ? (
                        <>
                          <Button type="button" variant="ghost" size="sm" className="min-h-11" onClick={() => setRemoving(null)}>Keep it</Button>
                          <Button type="button" variant="outline" size="sm" className="min-h-11 text-destructive" disabled={remove.isPending} onClick={() => remove.mutate(film.id)}>Remove for everyone</Button>
                        </>
                      ) : (
                        <button type="button" onClick={() => setRemoving(film.id)} className="touch-target min-h-11 px-2 text-xs font-semibold text-muted-foreground hover:text-foreground">
                          Remove<span className="sr-only"> {film.title}</span>
                        </button>
                      )}
                    </div>
                  ) : null}
                </li>
              )
            })}
          </ul>
        )}
      </section>

      {readOnly ? null : (
        <div className="space-y-2">
          <Ideas on={on} busy={add.isPending} onAdd={(idea) => add.mutate({ title: idea.title, input: { movieId: idea.movieId } })} />
          {onNight ? <FromWatchlists films={films} busy={add.isPending} onAdd={(film) => add.mutate(film)} /> : null}
        </div>
      )}
    </div>
  )
}

/** An expandable section under a list: somewhere to add from. */
function Fold({ title, open, onToggle, children }: { title: string; open: boolean; onToggle: () => void; children: ReactNode }) {
  return (
    <div className="archive-panel px-3">
      <button type="button" aria-expanded={open} onClick={onToggle} className="flex min-h-12 w-full items-center justify-between gap-2 text-left text-sm font-semibold">
        <span className="min-w-0 break-words">{title}</span>
        <ChevronDown aria-hidden className={`size-4 shrink-0 text-muted-foreground transition-transform ${open ? 'rotate-180' : ''}`} />
      </button>
      {open ? children : null}
    </div>
  )
}

/** The reader's watchlists, each opening to the films on it (AU2, #475). */
function FromWatchlists({ films, busy, onAdd }: { films: MovieListFilm[]; busy: boolean; onAdd: (film: FilmToAdd) => void }) {
  const watchlists = useQuery({ queryKey: ['watchlists'], queryFn: fetchWatchlists })
  return <>{(watchlists.data?.items ?? []).filter((watchlist) => watchlist.films > 0).map((watchlist) => <FromWatchlist key={watchlist.id} watchlist={watchlist} films={films} busy={busy} onAdd={onAdd} />)}</>
}

function FromWatchlist({ watchlist, films, busy, onAdd }: { watchlist: Watchlist; films: MovieListFilm[]; busy: boolean; onAdd: (film: FilmToAdd) => void }) {
  const [open, setOpen] = useState(false)
  const on = { watchlistId: watchlist.id }
  const listed = useQuery({ queryKey: listKey(on), queryFn: () => fetchMovieList(on), enabled: open })
  const here = (film: MovieListFilm) => films.some((other) =>
    (film.movieId !== null && other.movieId === film.movieId) || (film.tmdbId !== null && other.tmdbId === film.tmdbId))
  const input = (film: MovieListFilm): FilmForNight => film.movieId
    ? { movieId: film.movieId }
    : { tmdbId: film.tmdbId ?? 0, title: film.title, year: film.year, posterPath: film.posterPath }
  return (
    <Fold title={`From ${watchlist.name}`} open={open} onToggle={() => setOpen(!open)}>
      {listed.data ? (
        <ul aria-label={`Films on ${watchlist.name}`} className="divide-y divide-border border-t border-border">
          {listed.data.items.map((film) => (
            <li key={film.id} className="flex items-center gap-3 py-2">
              <Poster path={film.posterPath} title={film.title} size="w92" decorative className="w-10 shrink-0 rounded-sm" />
              <span className="min-w-0 flex-1">
                <span className="block break-words text-sm font-semibold leading-tight">{film.title}</span>
                <span className="block text-xs text-muted-foreground">{[film.year, where(film)].filter(Boolean).join(' · ')}</span>
              </span>
              {here(film) ? <span className="text-xs font-semibold text-muted-foreground">Added</span> : (
                <Button type="button" variant="outline" size="sm" className="min-h-11" disabled={busy} onClick={() => onAdd({ title: film.title, input: input(film) })}>
                  Add film<span className="sr-only"> {film.title}</span>
                </Button>
              )}
            </li>
          ))}
        </ul>
      ) : (
        <p className="border-t border-border py-3 text-sm text-muted-foreground">
          {listed.isError ? queryErrorMessage(listed.error, 'The watchlist could not be loaded.') : 'Getting the watchlist…'}
        </p>
      )}
    </Fold>
  )
}

/** Ten from the shelf for whoever is stuck. None is on the list until somebody adds it. */
function Ideas({ on, busy, onAdd }: { on: ListOn; busy: boolean; onAdd: (idea: MovieListIdea) => void }) {
  const [open, setOpen] = useState(false)
  const listed = useQuery({ queryKey: ['movie-list-ideas', listKey(on)[1]], queryFn: () => fetchMovieIdeas(on), enabled: open })
  return (
    <Fold title="Stuck for ideas?" open={open} onToggle={() => setOpen(!open)}>
      {listed.data ? (
        listed.data.items.length > 0 ? (
          <ul aria-label="Ideas from the shelf" className="divide-y divide-border border-t border-border">
            {listed.data.items.map((idea) => (
              <li key={idea.movieId} className="flex items-center gap-3 py-2">
                <Poster path={idea.posterPath} title={idea.title} size="w92" decorative className="w-10 shrink-0 rounded-sm" />
                <span className="min-w-0 flex-1">
                  <Link to={`/movies/${idea.movieId}`} className="list-link block break-words text-sm font-semibold leading-tight hover:underline">{idea.title}</Link>
                  <span className="block text-xs text-muted-foreground">{[idea.year, idea.reason === 'worthARewatch' ? 'Worth a rewatch' : 'Not in anyone’s diary'].filter(Boolean).join(' · ')}</span>
                </span>
                <Button type="button" variant="outline" size="sm" className="min-h-11" disabled={busy} onClick={() => onAdd(idea)}>
                  Add film<span className="sr-only"> {idea.title}</span>
                </Button>
              </li>
            ))}
          </ul>
        ) : <p className="border-t border-border py-3 text-sm text-muted-foreground">Nothing on the shelf to suggest.</p>
      ) : (
        <p className="border-t border-border py-3 text-sm text-muted-foreground">
          {listed.isError ? queryErrorMessage(listed.error, 'Ideas could not be loaded.') : 'Looking along the shelf…'}
        </p>
      )}
    </Fold>
  )
}
