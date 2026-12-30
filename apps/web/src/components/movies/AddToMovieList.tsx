import { useMutation, useQueryClient } from '@tanstack/react-query'
import { Popcorn } from 'lucide-react'
import { Link } from 'react-router'

import { Button } from '@/components/ui/button'
import { addToMovieList, type FilmForNight } from '@/lib/movie-night-api'
import { putList } from '@/lib/movie-nights'
import { queryErrorMessage } from '@/lib/query-state'

/**
 * A film's way onto the movie list, from its own page or the card of one nobody owns — AT2
 * (#474). It stays on the page: what happened is said under the button, with a link to the list.
 */
export function AddToMovieList({ film }: { film: FilmForNight }) {
  const queryClient = useQueryClient()
  const add = useMutation({
    mutationFn: () => addToMovieList(film),
    onSuccess: (list) => putList(queryClient, list),
  })
  return (
    <div className="min-w-0">
      <Button type="button" variant="outline" disabled={add.isPending} onClick={() => add.mutate()}>
        <Popcorn aria-hidden /> Add to the list
      </Button>
      {/* Always there, so a screen reader hears what arrives in it. */}
      <div role="status">
        {add.data ? (
          <p className="flex flex-wrap items-center gap-x-3 text-sm text-success">
            <span>{add.data.alreadyThere ? 'It was already on the movie list. It has your upvote.' : 'Added to the movie list.'}</span>
            <Link to="/movie-night" className="inline-flex min-h-11 items-center font-semibold text-primary underline">View the list</Link>
          </p>
        ) : null}
      </div>
      {add.isError ? <p role="alert" className="text-sm text-destructive">{queryErrorMessage(add.error, 'That film could not be added.')}</p> : null}
    </div>
  )
}
