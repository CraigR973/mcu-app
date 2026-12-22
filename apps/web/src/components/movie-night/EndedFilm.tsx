import { Link } from 'react-router'
import type { MovieNightMatch, MovieNightSession } from '@mcu/shared/movie-night'

import { FilmFacts } from '@/components/movie-night/FilmParts'
import { SayWatched } from '@/components/movie-night/SayWatched'
import { Poster } from '@/components/movies/Poster'
import { questionOn, questionWords } from '@/lib/did-you-watch'
import { whoPicked } from '@/lib/night-words'

/**
 * The film of a night that is over, above its list: the one settled on, or else the last everyone
 * agreed on. From the morning after a settled night it asks whether they watched it, as Home does,
 * and then says what was answered (AL5, #422). The question stays here after Home stops asking.
 * Since AO1 (#434) a night nobody settled whose only match was this film says it was taken as the
 * film by itself.
 */
export function EndedFilm({ night, film, you, onWatched }: {
  night: MovieNightSession
  film: MovieNightMatch
  you: string | undefined
  onWatched: (night: MovieNightSession) => void
}) {
  const ask = questionOn(night, you)
  const said = night.watched ?? null
  const words = ask && said?.asked ? questionWords(ask) : null
  // To somebody who was not in, and when nobody has answered, there is nothing to say.
  const anything = said && (said.asked || said.you !== null || said.by.length > 0)
  return (
    <section aria-labelledby="the-film" className="archive-panel space-y-4 p-4">
      <div className="flex items-center gap-4">
        <Poster path={film.posterPath} title={film.title} decorative eager className="w-24 shrink-0 rounded-md shadow-soft" />
        <div className="min-w-0 space-y-1.5">
          <h2 id="the-film" className="break-words font-display text-xl font-semibold leading-tight">{words ? words.title : film.title}</h2>
          {words ? (
            words.detail ? <p className="text-sm text-muted-foreground">{words.detail}</p> : null
          ) : (
            <>
              {night.settled ? null : <p className="text-sm">{whoPicked(night, you)} it</p>}
              <FilmFacts film={film} />
            </>
          )}
          {said?.byRule ? <p className="text-sm text-muted-foreground">Settled by itself: everyone picked {film.title}.</p> : null}
          {film.movieId ? <Link to={`/movies/${film.movieId}`} className="list-link inline-flex min-h-11 items-center text-sm font-semibold text-primary hover:underline">About the film</Link> : null}
        </div>
      </div>
      {ask && said && anything ? <SayWatched ask={{ ...ask, said }} you={you} onWatched={onWatched} /> : null}
    </section>
  )
}
