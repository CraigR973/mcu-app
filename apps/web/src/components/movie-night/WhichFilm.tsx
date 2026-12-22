import type { MovieNightSession } from '@mcu/shared/movie-night'

import { SayWatched } from '@/components/movie-night/SayWatched'
import { Poster } from '@/components/movies/Poster'
import { questionOn, questionWords } from '@/lib/did-you-watch'

/**
 * A night nobody settled, once it is over: which of its films it was, if any — AO1 (#434). Above
 * its list, as `EndedFilm` is for a night with a film, and asked here for as long as nobody has
 * said. Once somebody says a film, the night is settled on it and `EndedFilm` takes over.
 */
export function WhichFilm({ night, you, onWatched }: {
  night: MovieNightSession
  you: string | undefined
  onWatched: (night: MovieNightSession) => void
}) {
  const ask = questionOn(night, you)
  const said = night.watched ?? null
  if (!ask || !said) return null
  const words = questionWords(ask)
  return (
    <section aria-labelledby="which-film" className="archive-panel space-y-4 p-4">
      <div className="flex items-center gap-4">
        <div className="flex shrink-0 -space-x-6">
          {ask.choices.slice(0, 3).map((choice) => (
            <Poster key={choice.suggestionId} path={choice.posterPath} title={choice.title} decorative className="w-14 rounded-md border border-border shadow-soft" />
          ))}
        </div>
        <div className="min-w-0 space-y-1.5">
          <h2 id="which-film" className="break-words font-display text-xl font-semibold leading-tight">
            {said.asked ? words.title : 'Nobody settled on a film'}
          </h2>
          {said.asked && words.detail ? <p className="text-sm text-muted-foreground">{words.detail}</p> : null}
        </div>
      </div>
      <SayWatched ask={{ ...ask, said }} you={you} onWatched={onWatched} />
    </section>
  )
}
