import { useEffect, useRef, useState } from 'react'
import { useMutation, useQueryClient } from '@tanstack/react-query'
import { Check } from 'lucide-react'
import type { MovieNightSession, MovieNightWatched } from '@mcu/shared/movie-night'

import { Stars } from '@/components/movies/Stars'
import { Button } from '@/components/ui/button'
import { ApiError } from '@/lib/api'
import { loggedWords, questionWords, stillAsking, type ShownWatch } from '@/lib/did-you-watch'
import { listNames } from '@/lib/people'
import { queryErrorMessage } from '@/lib/query-state'

/** What an answer changes: a diary, what a film says of it, and the lists that filter on it. */
const CHANGED = ['watch-log', 'movies', 'movie', 'search', 'movie-nights']

interface Answer {
  /** Null takes back what was said. */
  watched: boolean | null
  everyone: boolean
}

/**
 * The answers to "Did you watch it?", then what was said — AL5 (#422). On Home, on Needs you and on
 * the night's own page. Nothing is logged unless somebody taps, and every answer can be taken back.
 *
 * Its calls are asked for on the tap: Home has no other use for a night's own.
 */
export function SayWatched({ ask, you, onWatched }: {
  ask: ShownWatch
  you: string | undefined
  /** The night as the answer left it. */
  onWatched: (night: MovieNightSession) => void
}) {
  const queryClient = useQueryClient()
  const status = useRef<HTMLParagraphElement>(null)
  const yes = useRef<HTMLButtonElement>(null)
  // Whether it was answered here, just now: the words for that are not the ones for a later visit.
  // A list says so itself, for its row can be drawn afresh in the moment the answer lands.
  const [justNow, setJustNow] = useState(ask.justNow ?? false)
  const asking = stillAsking(ask.said)
  const words = questionWords(ask)

  const answer = useMutation({
    mutationFn: async ({ watched, everyone }: Answer) =>
      (await import('@/lib/movie-night-api')).sayWatched(ask.sessionId, watched, everyone),
    onSuccess: (night) => {
      setJustNow(true)
      onWatched(night)
      for (const key of CHANGED) void queryClient.invalidateQueries({ queryKey: [key] })
    },
    onError: async (cause) => {
      // Somebody else has said since this was drawn. The refusal's words, and then what they said.
      if (!(cause instanceof ApiError) || cause.status !== 409) return
      const night = await (await import('@/lib/movie-night-api')).fetchMovieNight(ask.sessionId).catch(() => null)
      if (!night) return
      setJustNow(true)
      onWatched(night)
    },
  })
  // The button that was tapped has gone, and what it did is in its place.
  useEffect(() => {
    if (justNow) (asking ? yes : status).current?.focus({ preventScroll: true })
  }, [justNow, asking])

  const say = (watched: boolean | null, everyone = true) => answer.mutate({ watched, everyone })
  return (
    <div className="space-y-2">
      {asking ? (
        <>
          <Button ref={yes} type="button" className="w-full" disabled={answer.isPending} onClick={() => say(true, !ask.justYou)}>{words.yes}</Button>
          {ask.justYou ? (
            <Button type="button" variant="outline" className="w-full" disabled={answer.isPending} onClick={() => say(false, false)}>{words.no}</Button>
          ) : (
            <div className="grid grid-cols-2 gap-2">
              <Button type="button" variant="outline" disabled={answer.isPending} onClick={() => say(true, false)}>Just me</Button>
              <Button type="button" variant="outline" disabled={answer.isPending} onClick={() => say(false)}>{words.no}</Button>
            </div>
          )}
        </>
      ) : ask.said ? (
        <Said said={ask.said} title={ask.title} you={you} justNow={justNow} statusRef={status} undoing={answer.isPending} onUndo={() => say(null)} />
      ) : null}
      {answer.isError ? <p role="alert" className="text-sm text-destructive">{queryErrorMessage(answer.error, 'That was not saved. Try again.')}</p> : null}
    </div>
  )
}

function Said({ said, title, you, justNow, statusRef, undoing, onUndo }: {
  said: MovieNightWatched
  title: string
  you: string | undefined
  justNow: boolean
  statusRef: React.RefObject<HTMLParagraphElement>
  undoing: boolean
  onUndo: () => void
}) {
  const undo = said.canUndo ? (
    <Button type="button" variant="outline" size="sm" className="shrink-0" disabled={undoing} onClick={onUndo}>Undo</Button>
  ) : null
  const line = 'min-w-0 flex-1 focus:outline-none'
  if (said.you) {
    return (
      <>
        <div className="flex items-center gap-3 rounded-lg border border-success/40 bg-success/10 px-3 py-2">
          <p ref={statusRef} role="status" tabIndex={-1} className={`${line} flex items-center gap-2 text-sm font-semibold text-success`}>
            <Check className="size-5 shrink-0" aria-hidden />{loggedWords(said, you)}
          </p>
          {undo}
        </div>
        {said.viewing ? <RateIt key={said.viewing.id} viewing={said.viewing} title={title} /> : null}
      </>
    )
  }
  if (said.you === false) {
    return (
      <div className="flex items-center gap-3">
        <p ref={statusRef} role="status" tabIndex={-1} className={`${line} text-sm`}>
          {justNow ? `No problem. ${title} is back on the list for next time.` : 'You didn’t watch it.'}
        </p>
        {undo}
      </div>
    )
  }
  // Somebody who was not in, reading what those who were have said.
  return said.by.length > 0 ? <p className="text-sm text-muted-foreground">{listNames(said.by.map((person) => person.displayName))} watched it.</p> : null
}

/** Their stars for that viewing, which show as they are tapped, over whatever was last saved. */
function RateIt({ viewing, title }: { viewing: NonNullable<MovieNightWatched['viewing']>; title: string }) {
  const queryClient = useQueryClient()
  const [rating, setRating] = useState(viewing.rating)
  const saved = useRef(viewing.rating)
  const rate = useMutation({
    // In the order they were tapped, so the last one is the one kept.
    scope: { id: `rate:${viewing.id}` },
    mutationFn: async (next: number | null) => (await import('@/lib/movie-night-api')).rateViewing(viewing.id, next),
    onSuccess: (entry) => {
      saved.current = entry.personalRating
      for (const key of CHANGED) void queryClient.invalidateQueries({ queryKey: [key] })
    },
    onError: () => setRating(saved.current),
  })
  return (
    <div className="pt-1">
      <p className="text-sm font-semibold">What did you think of {title}?</p>
      <div className="-ml-2 mt-0.5">
        <Stars label={`Your rating for ${title}`} large value={rating} onChange={(next) => { setRating(next); rate.mutate(next) }} />
      </div>
      {rate.isError ? <p role="alert" className="text-sm text-destructive">{queryErrorMessage(rate.error, 'Your stars were not saved. Try again.')}</p> : null}
    </div>
  )
}
