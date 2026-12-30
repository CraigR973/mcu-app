import { useEffect, useRef } from 'react'
import { useMutation } from '@tanstack/react-query'
import { Popcorn } from 'lucide-react'
import { Link } from 'react-router'

import { Poster } from '@/components/movies/Poster'
import { Button } from '@/components/ui/button'
import type { NeedsYouRowData } from '@/lib/needs-you'
import { queryErrorMessage } from '@/lib/query-state'

/** A movie night somebody asked you to, until you open it — AL3 (#422): who asked, when, who else,
 *  how many films, and the way in. Since AL4 you can say no from here, and take it back. */
export function NightInviteRow({ row, night, onAnswered }: {
  row: NeedsYouRowData
  night: NonNullable<NeedsYouRowData['night']>
  onAnswered: (sessionId: string, cantMakeIt: boolean) => Promise<void>
}) {
  const undo = useRef<HTMLButtonElement>(null)
  const posters = row.posters ?? []
  const answer = useMutation({
    // Asked for on the tap: Home has no other use for a night's own calls.
    mutationFn: async (cantMakeIt: boolean) => (await import('@/lib/movie-night-api')).sayCantMakeIt(night.sessionId, cantMakeIt),
    onSuccess: (_, cantMakeIt) => onAnswered(night.sessionId, cantMakeIt),
  })
  // The button that was tapped has gone, and Undo is in its place.
  const { turnedDown } = night
  useEffect(() => {
    if (turnedDown) undo.current?.focus({ preventScroll: true })
  }, [turnedDown])
  return (
    <div className="py-3">
      {turnedDown ? (
        <div className="flex items-center gap-3">
          <p role="status" className="min-w-0 flex-1 text-sm">{row.title}</p>
          <Button ref={undo} type="button" variant="outline" size="sm" disabled={answer.isPending} onClick={() => answer.mutate(false)}>Undo</Button>
        </div>
      ) : (
        <>
          <div className="flex items-center gap-3">
            {posters.length > 0 ? (
              <span aria-hidden className="flex shrink-0">
                {posters.map((path, place) => (
                  <Poster key={path} path={path} title="" size="w92" decorative className={`h-[3.75rem] w-10 rounded-sm border border-border ${place > 0 ? '-ml-[1.375rem]' : ''}`} />
                ))}
              </span>
            ) : (
              <span aria-hidden className="flex size-10 shrink-0 items-center justify-center rounded-full bg-primary/15 text-primary"><Popcorn className="size-5" /></span>
            )}
            <span className="min-w-0 flex-1">
              <span className="block break-words text-sm font-semibold">{row.title}</span>
              <span className="mt-0.5 block text-xs text-muted-foreground">{row.detail}</span>
            </span>
          </div>
          <div className="mt-3 space-y-2">
            <Button asChild className="w-full"><Link to={row.to ?? '/movie-night'}>{night.settled ? 'See the film' : 'See the list'}</Link></Button>
            <Button type="button" variant="outline" className="w-full" disabled={answer.isPending} onClick={() => answer.mutate(true)}>Can’t make it</Button>
          </div>
        </>
      )}
      {answer.isError ? <p role="alert" className="mt-2 text-xs text-destructive">{queryErrorMessage(answer.error, 'That was not saved. Try again.')}</p> : null}
    </div>
  )
}
