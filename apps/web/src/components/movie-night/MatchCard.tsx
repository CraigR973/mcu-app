import { BookCheck, MapPin } from 'lucide-react'
import type { MovieNightMatch } from '@mcu/shared/movie-night'

import { Poster } from '@/components/movies/Poster'
import { Button } from '@/components/ui/button'
import { yearAndRuntime } from '@/lib/night-words'
import { placeLabel } from '@/lib/place'
import { formatShortDate } from '@/lib/utils'

/**
 * The match: what you agreed on, how long it runs and where the disc is (AE10, #355). The first
 * thing on the page, and small enough to be seen whole on a phone, since AL2 (#422): opened from
 * the "It's a match" push, it used to start 741 px down an 844 px screen.
 */
export function MatchCard({ match, heading: Heading, who, logging, logError, onLog, onKeepPicking }: {
  match: MovieNightMatch
  /** The page's own heading while the match is all there is on it. */
  heading: 'h1' | 'h2'
  /** "You and Mark both picked". */
  who: string
  logging: boolean
  logError: string | null
  onLog: () => void
  /** Not offered once the night has ended: there is nothing left to pick. */
  onKeepPicking?: () => void
}) {
  const facts = yearAndRuntime(match)
  const shelved = (match.places ?? []).filter((place) => Boolean(place.location || place.section || place.shelf))
  return (
    <div role="status" className="w-full rounded-lg border-2 border-success bg-success/10 px-5 py-5 text-center">
      <Poster path={match.posterPath} title={match.title} decorative eager className="mx-auto w-36 rounded-md shadow-soft" />
      <Heading className="mt-3 font-display text-2xl font-semibold text-success">It's a match</Heading>
      <p className="mt-1 text-base">{who}</p>
      <p className="font-display text-xl font-semibold leading-tight">{match.title}</p>
      <div className="mt-2 space-y-1 text-sm">
        {facts ? <p className="text-muted-foreground">{facts}</p> : null}
        {shelved.length > 0 ? (
          <ul aria-label="Where the disc is">
            {shelved.map((place, index) => (
              <li key={index} className="flex items-center justify-center gap-1.5 font-semibold">
                <MapPin className="h-4 w-4 shrink-0 text-success" aria-hidden />
                {placeLabel(place)}
              </li>
            ))}
          </ul>
        ) : (
          <p className="text-muted-foreground">{match.movieId ? 'No shelf recorded for this film' : 'Not on the shelf'}</p>
        )}
      </div>
      <div className="mt-4 space-y-2">
        {match.loggedAt ? (
          <p className="flex min-h-11 items-center justify-center gap-1.5 text-sm font-semibold text-success">
            <BookCheck className="h-4 w-4" aria-hidden />
            {/* AJ2 (#411): "everyone" whatever the number, never "both of you". */}
            Logged for everyone · {formatShortDate(match.loggedAt)}
          </p>
        ) : (
          <Button className="w-full" onClick={onLog} disabled={logging}>
            <BookCheck aria-hidden /> Log it for everyone
          </Button>
        )}
        {onKeepPicking ? <Button variant="outline" className="w-full" onClick={onKeepPicking}>Keep picking</Button> : null}
      </div>
      {logError ? <p role="alert" className="mt-2 text-sm text-destructive">{logError}</p> : null}
    </div>
  )
}
