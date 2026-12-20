import type { MovieNightSession } from '@mcu/shared/movie-night'

import { SayWatched } from '@/components/movie-night/SayWatched'
import { Poster } from '@/components/movies/Poster'
import { useAuth } from '@/context/auth'
import { questionWords, stillAsking, type ShownWatch } from '@/lib/did-you-watch'

/** "Did you watch it?", on Home and Needs you the morning after a settled night — AL5 (#422). Once
 *  it is answered, what was said is there instead, until they leave the page. */
export function WatchRow({ watch, onWatched }: { watch: ShownWatch; onWatched: (night: MovieNightSession) => void }) {
  const { profile } = useAuth()
  const words = questionWords(watch)
  return (
    <div className="space-y-3 py-3">
      {stillAsking(watch.said) ? (
        <div className="flex items-center gap-3">
          <Poster path={watch.posterPath} title={watch.title} size="w92" decorative className="w-11 shrink-0 rounded-sm border border-border" />
          <span className="min-w-0 flex-1">
            <span className="block break-words text-sm font-semibold">{words.title}</span>
            {words.detail ? <span className="mt-0.5 block text-xs text-muted-foreground">{words.detail}</span> : null}
          </span>
        </div>
      ) : null}
      <SayWatched ask={watch} you={profile?.id} onWatched={onWatched} />
    </div>
  )
}
