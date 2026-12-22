import type { CinemaTrip } from '@mcu/shared'

import { SayWatched } from '@/components/movie-night/SayWatched'
import { questionOnTrip, questionWords } from '@/lib/did-you-watch'

/**
 * "Did you watch it?" on a cinema trip's page, from six the morning after the showing — AN2 (#430),
 * as a night's page asks it (AL5, #427): the same words and answers as Home's, then what was said
 * ("You and Mark saw it"), with Undo. It stays here after Home stops asking. Nothing for a cancelled
 * trip or a listing with no film: the API sends no question for those.
 */
export function TripWatched({ trip, you, onTrip }: {
  trip: CinemaTrip
  you: string | undefined
  /** The trip as the answer left it. */
  onTrip: (trip: CinemaTrip) => void
}) {
  const ask = questionOnTrip(trip)
  const said = trip.watched
  // To somebody who was not going, when nobody going has said, there is nothing to say.
  if (!ask || !said || !(said.asked || said.you !== null || said.by.length > 0)) return null
  const words = said.asked ? questionWords(ask) : null
  return (
    <section aria-labelledby="did-you-watch" className="archive-panel space-y-3 p-4">
      <h2 id="did-you-watch" className="section-heading text-lg">{words ? words.title : 'After the showing'}</h2>
      {words?.detail ? <p className="text-sm text-muted-foreground">{words.detail}</p> : null}
      <SayWatched ask={ask} you={you} onWatched={() => undefined} onTrip={onTrip} />
    </section>
  )
}
