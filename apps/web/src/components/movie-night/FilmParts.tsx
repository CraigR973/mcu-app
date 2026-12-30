import { MapPin } from 'lucide-react'
import type { MovieNightMatch } from '@mcu/shared/movie-night'

import { yearAndRuntime } from '@/lib/night-words'
import { placeLabel } from '@/lib/place'
import { cn } from '@/lib/utils'

/** How long a film runs and where its disc is, which is what is left to know once it is chosen
 *  (AE10, #355). */
export function FilmFacts({ film, className }: { film: MovieNightMatch; className?: string }) {
  const facts = yearAndRuntime(film)
  const shelved = (film.places ?? []).filter((place) => Boolean(place.location || place.section || place.shelf))
  return (
    <div className={cn('flex flex-col gap-1 text-sm', className)}>
      {facts ? <p className="text-muted-foreground">{facts}</p> : null}
      {shelved.length > 0 ? (
        <ul aria-label="Where the disc is" className="space-y-1">
          {shelved.map((place, index) => (
            <li key={index} className="flex items-center gap-1.5 font-semibold">
              <MapPin className="h-4 w-4 shrink-0 text-success" aria-hidden />
              {placeLabel(place)}
            </li>
          ))}
        </ul>
      ) : (
        <p className="text-muted-foreground">{film.movieId ? 'No shelf recorded for this film' : 'Not on the shelf'}</p>
      )}
    </div>
  )
}
