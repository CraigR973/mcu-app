import type { ReactNode } from 'react'
import type { MovieNightCandidate, MovieNightClosest, MovieNightMatch, MovieNightParticipant, MovieNightSession } from '@mcu/shared/movie-night'

import { FilmLine } from '@/components/movie-night/FilmParts'
import { NightFilms } from '@/components/movie-night/NightFilms'
import { NightNote, NotOpenedNote } from '@/components/movie-night/NightNote'
import { Button } from '@/components/ui/button'
import { choosingLine, notOpened, quietLine, waitingFor, whoChose } from '@/lib/night-stage'
import { matchKey, othersIn } from '@/lib/night-words'

/** Who is being waited for, once you have finished: somebody who wandered off need not be. */
export function WaitingFor({ night, you, busy, onCarryOn }: {
  night: MovieNightSession
  you: string | undefined
  busy: boolean
  onCarryOn: (person: MovieNightParticipant) => void
}) {
  const { choosing, quiet } = waitingFor(night, you)
  const unopened = notOpened(night, you)
  const alone = othersIn(night, you).every((person) => person.cantMakeIt)
  return (
    <div className="space-y-2">
      {choosing.length > 0 ? <NightNote people={choosing}>{choosingLine(choosing)}</NightNote> : null}
      {quiet.map((person) => (
        <NightNote key={person.id} people={[person]} action={<Button type="button" size="sm" variant="outline" onClick={() => onCarryOn(person)} disabled={busy}>Don’t wait for {person.displayName}</Button>}>
          {quietLine(person)}
        </NightNote>
      ))}
      <NotOpenedNote night={night} people={unopened} />
      {alone ? <p className="text-sm text-muted-foreground">There’s nobody else to agree with yet. Ask someone, and a match is what everyone picks.</p> : null}
    </div>
  )
}

/** Films somebody has put forward since you finished, with a way to pick them where they are. */
export function AddedSince({ cards, you, onToggle }: { cards: MovieNightCandidate[]; you: string | undefined; onToggle: (card: MovieNightCandidate) => void }) {
  if (cards.length === 0) return null
  return (
    <section aria-labelledby="added-since" className="space-y-2">
      <h2 id="added-since" className="section-heading text-lg">Added since you finished</h2>
      <NightFilms label="Added since you finished" cards={cards} you={you} readOnly={false} onToggle={onToggle} />
    </section>
  )
}

/** What you picked, once you have finished. */
export function YourPicks({ cards }: { cards: MovieNightCandidate[] }) {
  if (cards.length === 0) return null
  return (
    <section aria-labelledby="your-picks">
      <h2 id="your-picks" className="section-heading text-lg">Your picks</h2>
      <ul aria-labelledby="your-picks" className="mt-1 divide-y divide-border">
        {cards.map((card) => <FilmLine key={card.suggestionId} film={card} />)}
      </ul>
    </section>
  )
}

/** Everyone has finished and agreed on nothing: the films most of them picked, with who did
 *  (#186 kept that from everyone until now), and any of them can still be the one. */
export function ClosestFilms({ closest, you, when, busy, onSettle }: {
  closest: MovieNightClosest[]
  you: string | undefined
  /** "tonight", or the day. */
  when: string
  busy: boolean
  onSettle: (film: MovieNightMatch) => void
}): ReactNode {
  if (closest.length === 0) return null
  return (
    <ul aria-label="The films that came closest" className="divide-y divide-border border-y border-border">
      {closest.map((near) => (
        <FilmLine key={matchKey(near.film)} film={near.film} note={whoChose(near, you)}>
          <Button type="button" size="sm" variant="outline" className="shrink-0 rounded-full" aria-label={`Watch this ${when}: ${near.film.title}`} onClick={() => onSettle(near.film)} disabled={busy}>
            Watch this
          </Button>
        </FilmLine>
      ))}
    </ul>
  )
}
