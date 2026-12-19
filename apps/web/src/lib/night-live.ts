import { useEffect, useState } from 'react'
import { useQuery, useQueryClient } from '@tanstack/react-query'
import type { MovieNightMatch, MovieNightSession } from '@mcu/shared/movie-night'

import { fetchMovieNight, fetchMovieNightCandidates, streamMovieNightEvents } from './movie-night-api'

/** How long before a dropped stream is opened again, doubling while nothing is heard. */
const FIRST_WAIT = 2_000
const LONGEST_WAIT = 60_000

/**
 * A night as it is now: the night itself, its films, and what the others do while it is open.
 *
 * Both are read again as the page opens and when it comes back into view (AL2, #422): somebody
 * who looks away for a minute and returns on the "It's a match" push used to be shown the night
 * as they had left it, for up to a minute.
 */
export function useNight(id: string) {
  const queryClient = useQueryClient()
  const [streamDown, setStreamDown] = useState(false)

  const session = useQuery({
    queryKey: ['movie-night', id],
    queryFn: () => fetchMovieNight(id),
    enabled: Boolean(id),
    refetchOnMount: 'always',
    refetchOnWindowFocus: 'always',
    // AE10 (#355), proposal C: read again every minute while the night is open and on screen,
    // which both says you have it open and keeps "3 picked" current. Paused in a background tab.
    refetchInterval: (query) => (query.state.data?.status === 'open' ? 60_000 : false),
  })
  const films = useQuery({
    queryKey: ['movie-night-candidates', id],
    queryFn: () => fetchMovieNightCandidates(id),
    enabled: Boolean(id),
    refetchOnMount: 'always',
    refetchOnWindowFocus: 'always',
  })

  // §8.4's realtime half. A match found by the *other* person's pick arrives here, and so does a
  // film they add, so the list is the same on both phones.
  useEffect(() => {
    if (!id) return
    let gone = false
    let again: ReturnType<typeof setTimeout> | undefined

    const listen = async (wait: number) => {
      let heard = false
      try {
        for await (const event of streamMovieNightEvents(id)) {
          if (gone) return
          heard = true
          setStreamDown(false)
          if (event.kind === 'suggestion') {
            void queryClient.invalidateQueries({ queryKey: ['movie-night-candidates', id] })
            continue
          }
          if (event.kind === 'match' && event.title) {
            // Shown at once; the read below adds where the disc is and how long it runs.
            const match: MovieNightMatch = {
              movieId: event.movieId ?? null,
              title: event.title,
              year: event.year ?? null,
              posterPath: event.posterPath ?? null,
              runtimeMinutes: null,
              places: [],
              loggedAt: null,
            }
            queryClient.setQueryData<MovieNightSession>(['movie-night', id], (night) => night && { ...night, match })
          }
          // A pick names no film: it changes only how many each person has picked (AE10, C).
          void queryClient.invalidateQueries({ queryKey: ['movie-night', id] })
        }
      } catch {
        if (!gone) setStreamDown(true)
      }
      if (gone) return
      // A phone that sleeps or changes network drops the stream, and it never came back. It is
      // opened again, and what was said meanwhile is read.
      again = setTimeout(() => {
        void queryClient.invalidateQueries({ queryKey: ['movie-night', id] })
        void queryClient.invalidateQueries({ queryKey: ['movie-night-candidates', id] })
        void listen(heard ? FIRST_WAIT : Math.min(wait * 2, LONGEST_WAIT))
      }, wait)
    }
    void listen(FIRST_WAIT)
    return () => {
      gone = true
      clearTimeout(again)
    }
  }, [id, queryClient])

  // Opening a night takes its invitation off Home, and what Home says of one in progress moves
  // with it (AL3, #422): read again by whoever goes back there.
  useEffect(() => () => void queryClient.invalidateQueries({ queryKey: ['needs-you'] }), [id, queryClient])

  // What is on screen may be behind: the stream is down, or the last read of either failed.
  return { session, films, outOfTouch: streamDown || session.isError || films.isError }
}
