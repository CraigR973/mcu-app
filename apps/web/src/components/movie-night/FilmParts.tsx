import type { ReactNode } from 'react'
import { BookCheck, MapPin } from 'lucide-react'
import type { MovieNightMatch } from '@mcu/shared/movie-night'

import { Poster } from '@/components/movies/Poster'
import { yearAndRuntime } from '@/lib/night-words'
import { placeLabel } from '@/lib/place'
import { cn, formatShortDate } from '@/lib/utils'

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

/** One film in a short list: what it is, a line about it, and what can be done with it. */
export function FilmLine({ film, note, children }: {
  film: { title: string; year?: number | null; runtimeMinutes?: number | null; posterPath: string | null }
  note?: string
  children?: ReactNode
}) {
  const facts = yearAndRuntime(film)
  return (
    <li className="flex items-center gap-3 py-2">
      <Poster path={film.posterPath} title={film.title} size="w92" decorative className="w-11 shrink-0 rounded-sm" />
      <span className="min-w-0 flex-1">
        <span className="block break-words text-[0.9375rem] font-semibold leading-tight text-foreground">{film.title}</span>
        {facts ? <span className="mt-0.5 block text-xs tabular-nums text-muted-foreground">{facts}</span> : null}
        {note ? <span className="mt-0.5 block text-xs font-semibold text-accent">{note}</span> : null}
      </span>
      {children}
    </li>
  )
}

/** "Logged for everyone", and when. AJ2 (#411): "everyone" whatever the number. */
export function LoggedLine({ at }: { at: string }) {
  return (
    <p className="flex min-h-11 items-center justify-center gap-1.5 text-sm font-semibold text-success">
      <BookCheck className="h-4 w-4" aria-hidden />
      Logged for everyone · {formatShortDate(at)}
    </p>
  )
}
