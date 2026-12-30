import { Link } from 'react-router'
import type { MovieNightMatch } from '@mcu/shared/movie-night'

import { FilmFacts } from '@/components/movie-night/FilmParts'
import { Poster } from '@/components/movies/Poster'

/** The film of a night that is over. */
export function EndedFilm({ film }: { film: MovieNightMatch }) {
  return (
    <section aria-labelledby="the-film" className="archive-panel space-y-4 p-4">
      <div className="flex items-center gap-4">
        <Poster path={film.posterPath} title={film.title} decorative eager className="w-24 shrink-0 rounded-md shadow-soft" />
        <div className="min-w-0 space-y-1.5">
          <h2 id="the-film" className="break-words font-display text-xl font-semibold leading-tight">{film.title}</h2>
          <FilmFacts film={film} />
          {film.movieId ? <Link to={`/movies/${film.movieId}`} className="list-link inline-flex min-h-11 items-center text-sm font-semibold text-primary hover:underline">About the film</Link> : null}
        </div>
      </div>
    </section>
  )
}
