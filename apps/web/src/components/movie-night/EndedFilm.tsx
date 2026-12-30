import { Link } from 'react-router'
import type { MovieNightMatch, MovieNightSession } from '@mcu/shared/movie-night'

import { FilmFacts } from '@/components/movie-night/FilmParts'
import { Poster } from '@/components/movies/Poster'
import { whoPicked } from '@/lib/night-words'

/** The film of a night that is over, above its list: the one settled on, or else the last everyone
 *  agreed on. */
export function EndedFilm({ night, film, you }: {
  night: MovieNightSession
  film: MovieNightMatch
  you: string | undefined
}) {
  return (
    <section aria-labelledby="the-film" className="archive-panel space-y-4 p-4">
      <div className="flex items-center gap-4">
        <Poster path={film.posterPath} title={film.title} decorative eager className="w-24 shrink-0 rounded-md shadow-soft" />
        <div className="min-w-0 space-y-1.5">
          <h2 id="the-film" className="break-words font-display text-xl font-semibold leading-tight">{film.title}</h2>
          {night.settled ? null : <p className="text-sm">{whoPicked(night, you)} it</p>}
          <FilmFacts film={film} />
          {film.movieId ? <Link to={`/movies/${film.movieId}`} className="list-link inline-flex min-h-11 items-center text-sm font-semibold text-primary hover:underline">About the film</Link> : null}
        </div>
      </div>
    </section>
  )
}
