import { useQuery } from '@tanstack/react-query'
import type { MovieNightSession } from '@mcu/shared/movie-night'

import { NightSheet } from '@/components/movie-night/NightSheet'
import { StartNight } from '@/components/movie-night/StartNight'
import { fetchMovieNights, type FilmForNight } from '@/lib/movie-night-api'
import { queryErrorMessage } from '@/lib/query-state'

/** Start a movie night from a film's own page, with that film on it first — AL5 (#422). Loaded when
 *  it is opened: a film's page has no other use for the form. */
export default function StartNightSheet({ film, title, onStarted, onClose }: {
  film: FilmForNight
  title: string
  /** The night just started: the film's page stays where it is and says so (AT1, #474). */
  onStarted: (night: MovieNightSession) => void
  onClose: () => void
}) {
  const nights = useQuery({ queryKey: ['movie-nights'], queryFn: fetchMovieNights })
  return (
    <NightSheet title="Start a movie night" detail={`${title} goes on it first, as your idea and your pick.`} onClose={onClose}>
      {nights.isError && !nights.data
        ? <p role="alert" className="text-sm text-destructive">{queryErrorMessage(nights.error, 'Who you can ask could not be loaded. Try again in a moment.')}</p>
        : <StartNight people={nights.data?.people} film={film} onStarted={onStarted} />}
    </NightSheet>
  )
}
