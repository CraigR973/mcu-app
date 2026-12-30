import { useState } from 'react'
import { useMutation, useQueryClient } from '@tanstack/react-query'
import { Copy, Loader2 } from 'lucide-react'
import { useNavigate } from 'react-router'
import type { MovieNightSession } from '@mcu/shared/movie-night'

import { WhenPicker } from '@/components/movie-night/WhenPicker'
import { Button } from '@/components/ui/button'
import { copyMovieNight } from '@/lib/movie-night-api'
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
  const copy = useMutation({
    mutationFn: () => copyMovieNight(night.id, planned ? new Date(planned).toISOString() : undefined),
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
      <p className="text-sm text-muted-foreground">The films come with it. Upvotes start again.</p>
      <Button type="submit" className="h-auto min-h-11 w-full whitespace-normal" disabled={copy.isPending || badTime}>
        {copy.isPending ? <Loader2 className="animate-spin" aria-hidden /> : <Copy aria-hidden />}
        {badTime ? 'Pick a date and time' : others.length > 0 ? `Copy and ask ${listNames(others)}` : 'Copy the night'}
      </Button>
      {copy.isError ? <p role="alert" className="text-sm text-destructive">{queryErrorMessage(copy.error, 'The night could not be copied.')}</p> : null}
    </form>
  )
}
