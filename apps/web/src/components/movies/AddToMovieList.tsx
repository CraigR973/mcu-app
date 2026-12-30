import { useState } from 'react'
import { useMutation, useQueryClient } from '@tanstack/react-query'
import { ListPlus, Loader2, Popcorn } from 'lucide-react'
import { Link } from 'react-router'
import type { MovieNightSession, Watchlist } from '@mcu/shared/movie-night'

import { Button } from '@/components/ui/button'
import { useAuth } from '@/context/auth'
import { addToMovieList, fetchMovieNights, fetchWatchlists, type FilmForNight, type ListOn } from '@/lib/movie-night-api'
import { putList } from '@/lib/movie-nights'
import { isOnTheNight } from '@/lib/night-stage'
import { comingUp } from '@/lib/night-rows'
import { nightTitle } from '@/lib/night-words'
import { queryErrorMessage } from '@/lib/query-state'

interface Target { list: ListOn; name: string; to: string; see: string }

/**
 * A film's way onto a movie night's list, or a watchlist, from its own page — AU2 (#475). It
 * stays on the page and names where the film went. With more than one place it could go, it
 * asks which.
 */
export function AddToMovieList({ film }: { film: FilmForNight }) {
  const queryClient = useQueryClient()
  const you = useAuth().profile?.id
  const [done, setDone] = useState<{ words: string; to: string; see: string } | null>(null)
  const [choices, setChoices] = useState<{ kind: 'night' | 'watchlist'; targets: Target[] } | null>(null)

  const add = useMutation({
    mutationFn: (target: Target) => addToMovieList(target.list, film),
    onSuccess: (list, target) => {
      putList(queryClient, target.list, list)
      setChoices(null)
      setDone({ words: list.alreadyThere ? `It was already on ${target.name}. It has your upvote.` : `Added to ${target.name}.`, to: target.to, see: target.see })
    },
  })
  const nightTarget = (night: MovieNightSession): Target => ({
    list: { nightId: night.id }, name: `the movie night: ${nightTitle(night, you)}`, to: `/movie-night/${night.id}`, see: 'See that night',
  })
  const watchlistTarget = (watchlist: Watchlist): Target => ({
    list: { watchlistId: watchlist.id }, name: watchlist.name, to: `/movie-night/watchlists/${watchlist.id}`, see: 'See the watchlist',
  })
  const find = useMutation({
    mutationFn: async (kind: 'night' | 'watchlist') => ({
      kind,
      targets: kind === 'night'
        ? comingUp((await fetchMovieNights()).items).filter((night) => isOnTheNight(night, you)).map(nightTarget)
        : (await fetchWatchlists()).items.map(watchlistTarget),
    }),
    onMutate: () => { setDone(null); setChoices(null); add.reset() },
    onSuccess: (found) => {
      // Only one night coming: there is nothing to ask.
      if (found.kind === 'night' && found.targets.length === 1) add.mutate(found.targets[0])
      else setChoices(found)
    },
  })
  const busy = find.isPending || add.isPending
  const problem = find.error ?? add.error

  return (
    <div className="min-w-0 space-y-2">
      <div className="flex flex-wrap gap-2">
        <Button type="button" variant="outline" disabled={busy} onClick={() => find.mutate('night')}>
          <Popcorn aria-hidden /> Add to movie night
        </Button>
        <Button type="button" variant="outline" disabled={busy} onClick={() => find.mutate('watchlist')}>
          <ListPlus aria-hidden /> Add to a watchlist
        </Button>
      </div>
      {choices && choices.targets.length > 0 ? (
        <fieldset className="space-y-1.5">
          <legend className="text-sm font-semibold">{choices.kind === 'night' ? 'Which movie night?' : 'Which watchlist?'}</legend>
          {choices.targets.map((target) => (
            <Button key={target.to} type="button" variant="outline" className="h-auto min-h-11 w-full justify-start whitespace-normal text-left" disabled={busy} onClick={() => add.mutate(target)}>
              {target.name.replace(/^the movie night: /, '')}
            </Button>
          ))}
        </fieldset>
      ) : null}
      {/* Always there, so a screen reader hears what arrives in it. */}
      <div role="status">
        {busy ? <p className="flex items-center gap-2 text-sm text-muted-foreground"><Loader2 className="h-4 w-4 animate-spin" aria-hidden />One moment</p> : null}
        {choices && choices.targets.length === 0 ? (
          <p className="flex flex-wrap items-center gap-x-3 text-sm">
            <span>{choices.kind === 'night' ? 'No movie night is coming up.' : 'You’re not on a watchlist yet.'}</span>
            <Link to="/movie-night" className="inline-flex min-h-11 items-center font-semibold text-primary underline">{choices.kind === 'night' ? 'Plan a night' : 'Make a watchlist'}</Link>
          </p>
        ) : null}
        {done ? (
          <p className="flex flex-wrap items-center gap-x-3 text-sm text-success">
            <span>{done.words}</span>
            <Link to={done.to} className="inline-flex min-h-11 items-center font-semibold text-primary underline">{done.see}</Link>
          </p>
        ) : null}
      </div>
      {problem ? <p role="alert" className="text-sm text-destructive">{queryErrorMessage(problem, 'That film could not be added.')}</p> : null}
    </div>
  )
}
