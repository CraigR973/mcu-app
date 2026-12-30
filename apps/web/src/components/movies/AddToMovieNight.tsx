import { lazy, Suspense, useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { Popcorn } from 'lucide-react'
import { Link } from 'react-router'

import { Button } from '@/components/ui/button'
import { useAuth } from '@/context/auth'
import { fetchMovieNights, type FilmForNight } from '@/lib/movie-night-api'
import { addFilmToNight, nightForFilm, takesFilms } from '@/lib/movie-nights'
import type { MovieNightSession, MovieNightSessionList } from '@mcu/shared/movie-night'
import { nightTitle } from '@/lib/night-words'
import { queryErrorMessage } from '@/lib/query-state'

const StartNightSheet = lazy(() => import('@/components/movie-night/StartNightSheet'))

/** What the list of nights says for "none of these: a new one". */
const NEW = 'new'

/**
 * A film's way into a movie night: on to an open one, or the first idea on a new one — AL5 (#422).
 * On a film's own page, and on the card of one nobody owns. Before, a film page offered nothing
 * until somebody had started a night somewhere else.
 *
 * It is one button whatever the nights turn out to be, and it is first, so it neither arrives under
 * a thumb nor moves from under one as they load. Which night it goes on is said after it, and a new
 * one can be picked there.
 *
 * **It stays on the film's page** (AT1, #474): adding says which night took the film, with a link to
 * it for whoever wants to go. It used to jump to the night.
 */
export function AddToMovieNight({ film, title }: { film: FilmForNight; title: string }) {
  const [picked, setPicked] = useState('')
  const [starting, setStarting] = useState(false)
  const [added, setAdded] = useState<{ id: string; title: string } | null>(null)
  const queryClient = useQueryClient()
  const { profile } = useAuth()
  // Read again as the page opens: a night started a moment ago is not in a list read before it.
  const nights = useQuery({ queryKey: ['movie-nights'], queryFn: fetchMovieNights, refetchOnMount: 'always' })
  const open = (nights.data?.items ?? []).filter((night) => takesFilms(night, profile?.id))
  const chosen = open.some((night) => night.id === picked) ? picked : ''
  const anew = picked === NEW || (nights.data !== undefined && open.length === 0)
  const say = (night: MovieNightSession) => setAdded({ id: night.id, title: nightTitle(night, profile?.id) })
  const add = useMutation({
    onMutate: () => setAdded(null),
    // The night picked, or the newest open night as it is now, never one from an older list.
    mutationFn: async () => {
      const night = await nightForFilm(queryClient, chosen, profile?.id)
      if (night) await addFilmToNight(queryClient, night, film)
      return night
    },
    // With none open by now, there is one to start.
    onSuccess: (id) => {
      const night = queryClient.getQueryData<MovieNightSessionList>(['movie-nights'])?.items.find((item) => item.id === id)
      if (night) say(night)
      else setStarting(true)
    },
  })
  return (
    <div className="min-w-0">
      <div className="flex min-h-11 min-w-0 items-center gap-2">
        <Button type="button" variant="outline" className="shrink-0" disabled={add.isPending} aria-haspopup={anew ? 'dialog' : undefined} onClick={() => (anew ? setStarting(true) : add.mutate())}>
          <Popcorn aria-hidden /> {anew ? 'Start a movie night' : 'Add to movie night'}
        </Button>
        {open.length > 0 ? (
          <select className="select-control min-w-0 max-w-xs flex-1 truncate pr-3" aria-label="Which movie night" value={picked === NEW ? NEW : chosen || open[0].id} onChange={(event) => { setPicked(event.target.value); setAdded(null) }}>
            {open.map((night) => <option key={night.id} value={night.id}>{nightTitle(night, profile?.id)}</option>)}
            <option value={NEW}>A new movie night</option>
          </select>
        ) : null}
      </div>
      {/* Always there, so a screen reader hears what arrives in it. */}
      <div role="status">
        {added ? (
          <p className="flex flex-wrap items-center gap-x-3 text-sm text-success">
            <span>Added to {added.title}.</span>
            <Link to={`/movie-night/${added.id}`} className="inline-flex min-h-11 items-center font-semibold text-primary underline">View the night</Link>
          </p>
        ) : null}
      </div>
      {add.isError ? <p role="alert" className="w-full text-sm text-destructive">{queryErrorMessage(add.error, 'That film could not be added.')}</p> : null}
      {starting ? <Suspense fallback={null}><StartNightSheet film={film} title={title} onStarted={(night) => { say(night); setPicked(night.id); setStarting(false) }} onClose={() => setStarting(false)} /></Suspense> : null}
    </div>
  )
}
