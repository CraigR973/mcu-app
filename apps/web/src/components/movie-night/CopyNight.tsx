import { useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { Copy, Loader2 } from 'lucide-react'
import { useNavigate } from 'react-router'
import type { MovieNightSession } from '@mcu/shared/movie-night'

import { WhenPicker } from '@/components/movie-night/WhenPicker'
import { Button } from '@/components/ui/button'
import { copyMovieNight, fetchCopyFilms } from '@/lib/movie-night-api'
import { othersIn } from '@/lib/night-words'
import { listNames } from '@/lib/people'
import { stillToCome } from '@/lib/planned-time'
import { queryErrorMessage } from '@/lib/query-state'

/** A past night again, on a new date, with its people and films; upvotes start again (#476). */
export function CopyNight({ night, you }: { night: MovieNightSession; you: string | undefined }) {
  const navigate = useNavigate()
  const queryClient = useQueryClient()
  const [open, setOpen] = useState(false)
  const [planned, setPlanned] = useState<string | null>(null)
  const [left, setLeft] = useState<ReadonlySet<string>>(new Set())
  const films = useQuery({ queryKey: ['movie-night-copy', night.id], queryFn: () => fetchCopyFilms(night.id), enabled: open })
  const items = films.data?.items ?? []
  const chosen = items.filter((film) => !left.has(film.id))
  const toggle = (id: string) => {
    const next = new Set(left)
    if (!next.delete(id)) next.add(id)
    setLeft(next)
  }
  const copy = useMutation({
    mutationFn: () =>
      copyMovieNight(
        night.id,
        planned ? new Date(planned).toISOString() : undefined,
        chosen.length === items.length ? undefined : chosen.map((film) => film.id),
      ),
    onSuccess: (made) => {
      void queryClient.invalidateQueries({ queryKey: ['movie-nights'] })
      navigate(`/movie-night/${made.id}`)
    },
  })
  const others = othersIn(night, you).map((person) => person.displayName)
  const badTime = planned !== null && !stillToCome(planned)

  if (!open) {
    return (
      <Button type="button" className="min-h-11 w-full" onClick={() => setOpen(true)}>
        <Copy aria-hidden /> Copy to a new date
      </Button>
    )
  }
  return (
    <form className="archive-panel space-y-4 p-4" onSubmit={(event) => { event.preventDefault(); copy.mutate() }}>
      <WhenPicker planned={planned} onChange={setPlanned} disabled={copy.isPending} />
      {films.isPending ? (
        <p className="text-sm text-muted-foreground">Getting the films…</p>
      ) : films.isError ? (
        <div role="alert" className="space-y-2">
          <p className="text-sm text-destructive">{queryErrorMessage(films.error, 'The films could not be loaded.')}</p>
          <Button type="button" variant="outline" className="min-h-11" onClick={() => void films.refetch()}>Try again</Button>
        </div>
      ) : items.length === 0 ? (
        <p className="text-sm text-muted-foreground">No films left to bring.</p>
      ) : (
        <fieldset className="space-y-1">
          <legend className="text-sm font-medium">Films to bring: {chosen.length} of {items.length}</legend>
          <Button type="button" variant="ghost" className="min-h-11 px-0" onClick={() => setLeft(chosen.length > 0 ? new Set(items.map((film) => film.id)) : new Set())}>
            {chosen.length > 0 ? 'Select none' : 'Select all'}
          </Button>
          <ul className="max-h-80 overflow-y-auto">
            {items.map((film) => (
              <li key={film.id}>
                <label className="flex min-h-11 items-center gap-3 py-1">
                  <input type="checkbox" className="size-5 shrink-0 accent-primary" checked={!left.has(film.id)} onChange={() => toggle(film.id)} />
                  <span className="min-w-0 text-sm">{film.year ? `${film.title} (${film.year})` : film.title}</span>
                </label>
              </li>
            ))}
          </ul>
          <p className="text-sm text-muted-foreground">Upvotes start again.</p>
        </fieldset>
      )}
      <Button type="submit" className="h-auto min-h-11 w-full whitespace-normal" disabled={copy.isPending || badTime || !films.isSuccess}>
        {copy.isPending ? <Loader2 className="animate-spin" aria-hidden /> : <Copy aria-hidden />}
        {badTime ? 'Pick a date and time' : others.length > 0 ? `Copy and ask ${listNames(others)}` : 'Copy the night'}
      </Button>
      {copy.isError ? <p role="alert" className="text-sm text-destructive">{queryErrorMessage(copy.error, 'The night could not be copied.')}</p> : null}
    </form>
  )
}
