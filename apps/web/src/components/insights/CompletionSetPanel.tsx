import { useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { ArrowLeft, Bookmark, Check, ExternalLink, Loader2 } from 'lucide-react'
import { Link } from 'react-router'

import { Poster } from '@/components/movies/Poster'
import { Button } from '@/components/ui/button'
import {
  addManyWanted,
  completionCountLabel,
  fetchCompletionSet,
  posterUrl,
  setTypeLabel,
} from '@/lib/api'
import { queryErrorMessage } from '@/lib/query-state'
import { cn } from '@/lib/utils'
import { useAuth } from '@/context/auth'
import { hasFullAccess } from '@/lib/access'
import { CountItAgain, DoesNotCount, WantFilm } from '@/components/insights/CompletionFilmActions'

interface Props {
  setId: string
  onBack: () => void
  /** Where the back control goes, in words: Home since W2, the list of sets otherwise. */
  backLabel?: string
}

/**
 * §11.2's "bulk add missing to wanted list".
 *
 * Sequential, and it does not stop at the first refusal: a film already on the list
 * answers 409, which is a success from the reader's point of view, and one bad entry in a
 * set of forty should not abandon the other thirty-nine. The result says what actually
 * happened rather than claiming a round number.
 */
function BulkAddMissing({ tmdbIds }: { tmdbIds: number[] }) {
  const queryClient = useQueryClient()
  const [confirming, setConfirming] = useState(false)

  const add = useMutation({
    mutationFn: () => addManyWanted(tmdbIds),
    onSuccess: () => {
      setConfirming(false)
      void queryClient.invalidateQueries({ queryKey: ['wanted'] })
      void queryClient.invalidateQueries({ queryKey: ['recommendations'] })
    },
  })

  if (tmdbIds.length === 0) return null

  return (
    <div className="space-y-2">
      {confirming ? (
        <div className="flex flex-wrap items-center gap-2">
          <Button type="button" size="sm" disabled={add.isPending} onClick={() => add.mutate()}>
            {add.isPending ? <Loader2 className="h-4 w-4 animate-spin" /> : null}
            Add all {tmdbIds.length}
          </Button>
          <Button type="button" size="sm" variant="ghost" onClick={() => setConfirming(false)}>
            Cancel
          </Button>
          <span className="text-xs text-muted-foreground">
            Each is fetched from TMDB, so this takes a moment.
          </span>
        </div>
      ) : (
        <Button type="button" size="sm" variant="outline" onClick={() => setConfirming(true)}>
          <Bookmark className="h-4 w-4" />
          {tmdbIds.length === 1 ? 'Add 1 to Wanted' : `Add all ${String(tmdbIds.length)} to Wanted`}
        </Button>
      )}
      {add.data ? (
        <p className="text-xs text-muted-foreground">
          Added {add.data.added}
          {add.data.alreadyThere > 0 ? `, ${add.data.alreadyThere} already there` : ''}
          {add.data.failed > 0 ? `, ${add.data.failed} could not be added` : ''}.
        </p>
      ) : null}
      {add.isError ? <p role="alert" className="text-xs text-destructive">{queryErrorMessage(add.error, 'The missing films could not be added to Wanted.')}</p> : null}
    </div>
  )
}

/**
 * One set's films — §11.2's "missing films list with posters".
 *
 * Owned films link to their detail page; missing ones do not, because there is nothing to
 * link to. That is the whole distinction the page exists to draw, so it is drawn with a
 * tick and a dimmed poster rather than with a colour alone.
 *
 * **The "add missing to wanted list" button is §11.2's, and Batch 13 dropped it.** There
 * was no `wanted_list` table then, so the button would have done nothing — the defect
 * `STATUS.md` gotcha 5 catalogues. Batch 18 built §3.5, so it is here now, doing what it
 * says.
 */
export function CompletionSetPanel({ setId, onBack, backLabel = 'All sets' }: Props) {
  const { profile } = useAuth()
  // AJ1 (#411): wants and exclusions are full access; a member reads the set.
  const fullAccess = hasFullAccess(profile?.role)
  const setQuery = useQuery({
    queryKey: ['completion-set', setId],
    queryFn: () => fetchCompletionSet(setId),
  })
  const set = setQuery.data

  return (
    // AF2 (#372): padded once. Home and the list of sets already hold the panel in the page's
    // own padding; a second 16 px each side left a phone's three columns 100 px wide.
    <div className="space-y-5">
      <button
        type="button"
        onClick={onBack}
        className="flex items-center gap-2 text-sm text-muted-foreground hover:text-foreground"
      >
        <ArrowLeft className="h-4 w-4" />
        {backLabel}
      </button>

      {setQuery.isError ? (
        <p className="text-sm text-destructive">
          {queryErrorMessage(setQuery.error, 'Could not load this set.')}
        </p>
      ) : !set ? (
        <p className="text-sm text-muted-foreground">Loading…</p>
      ) : (
        <>
          <div>
            <h1 className="text-2xl font-bold text-foreground">{set.setName}</h1>
            <p className="text-sm text-muted-foreground">
              {setTypeLabel(set.setType)} · {completionCountLabel(set)} ·{' '}
              {set.percentComplete}% complete
              {set.excludedCount > 0 ? ` · ${String(set.excludedCount)} not counted` : ''}
            </p>
            <div role="progressbar" aria-label={`${set.setName} completion`} aria-valuemin={0} aria-valuemax={100} aria-valuenow={set.percentComplete} className="mt-2 h-1.5 w-full overflow-hidden rounded-full bg-muted">
              <div
                className={cn(
                  'h-full rounded-full',
                  set.percentComplete === 100 ? 'bg-primary' : 'bg-warning',
                )}
                style={{ width: `${String(set.percentComplete)}%` }}
              />
            </div>
          </div>

          <section aria-labelledby="completion-missing" className="space-y-3">
            <h2 id="completion-missing" className="text-lg font-semibold">Missing films</h2>
            {set.films.some((film) => !film.owned && film.counts) ? null : (
              <p className="text-sm text-muted-foreground">None: every film that counts is on the shelf.</p>
            )}
            {profile?.role === 'admin' ? <BulkAddMissing tmdbIds={set.films.filter((film) => !film.owned && film.counts).map((film) => film.tmdbId)} /> : null}
            {/* AF2 (#372): a list, not a poster grid. A phone's grid columns were narrower than
                "Add to Wanted", which spilled into the next film. Each film has the row's width:
                its title wraps rather than being cut, and its buttons sit side by side beneath,
                wrapping onto a second line on the narrowest phones rather than overlapping. */}
            <ul className="divide-y divide-border">
              {set.films.filter((film) => !film.owned && film.counts).map((film) => (
                <li key={film.tmdbId} aria-label={film.title} className="flex gap-3 py-3">
                  <Poster path={film.posterPath} title={film.title} size="w92" decorative className="h-[4.5rem] w-12 shrink-0 rounded-sm border border-border opacity-60 grayscale" />
                  <div className="min-w-0 flex-1 space-y-1.5">
                    <p className="break-words text-sm font-semibold text-foreground" title={film.title}>
                      {film.title}
                      {film.year ? <span className="font-normal text-muted-foreground"> ({film.year})</span> : null}
                    </p>
                    <a
                      href={`https://www.themoviedb.org/movie/${String(film.tmdbId)}`}
                      target="_blank"
                      rel="noreferrer"
                      className="inline-flex items-center gap-1 text-xs text-primary underline-offset-4 hover:underline"
                    >
                      TMDB <ExternalLink className="h-3 w-3" aria-hidden />
                    </a>
                    <div className="flex flex-wrap items-center gap-2">
                      <WantFilm tmdbId={film.tmdbId} wanted={film.wanted} canAdd={fullAccess} label="Add to Wanted" />
                      {/* AE3: lost films, TV episodes and other versions, in this set only. */}
                      {fullAccess ? <DoesNotCount setId={set.id} film={film} /> : null}
                    </div>
                  </div>
                </li>
              ))}
            </ul>
          </section>

          {set.films.some((film) => !film.owned && !film.counts) ? (
            <section aria-labelledby="completion-not-counted" className="space-y-2">
              <h2 id="completion-not-counted" className="text-lg font-semibold">Not counted</h2>
              <p className="text-xs text-muted-foreground">Missing films either of you said do not count toward this set. They still count in other sets.</p>
              <ul className="divide-y divide-border">
                {set.films.filter((film) => !film.owned && !film.counts).map((film) => (
                  <li key={film.tmdbId} className="flex min-h-11 items-center gap-2 py-1 text-sm">
                    <span className="min-w-0 flex-1 truncate text-muted-foreground line-through" title={film.title}>
                      {film.title}
                      {film.year ? ` (${String(film.year)})` : ''}
                    </span>
                    {fullAccess ? <CountItAgain setId={set.id} film={film} /> : null}
                  </li>
                ))}
              </ul>
            </section>
          ) : null}

          <section aria-labelledby="completion-owned" className="space-y-3">
            <h2 id="completion-owned" className="text-lg font-semibold">On the shelf</h2>
            <ul className="grid grid-cols-3 gap-3 sm:grid-cols-4 md:grid-cols-6">
            {set.films.filter((film) => film.owned).map((film) => {
              const card = (
                <div className="space-y-1">
                  <div className="relative">
                    <img src={posterUrl(film.posterPath, 'w185')} alt="" loading="lazy" className="aspect-[2/3] w-full rounded object-cover" />
                    <span className="absolute right-1 top-1 rounded-full bg-primary p-1 text-primary-foreground" aria-label="Owned">
                      <Check className="h-3 w-3" aria-hidden />
                    </span>
                  </div>
                  <p className="truncate text-xs text-foreground" title={film.title}>{film.title}</p>
                  <p className="text-xs text-muted-foreground">{film.year ?? '—'}</p>
                </div>
              )
              return <li key={film.tmdbId}>{film.movieId ? <Link to={`/movies/${film.movieId}`}>{card}</Link> : card}</li>
            })}
            </ul>
          </section>
        </>
      )}
    </div>
  )
}
