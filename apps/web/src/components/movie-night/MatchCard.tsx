import type { ReactNode, RefObject } from 'react'
import { BookCheck, Popcorn } from 'lucide-react'
import type { MovieNightMatch } from '@mcu/shared/movie-night'

import { FilmFacts, LoggedLine } from '@/components/movie-night/FilmParts'
import { Poster } from '@/components/movies/Poster'
import { Button } from '@/components/ui/button'
import { matchKey } from '@/lib/night-words'

const CARD = 'w-full rounded-lg border-2 border-success bg-success/10 px-5 py-4 text-center'

function Agreed({ film, who, heading }: { film: MovieNightMatch; who: string | null; heading: ReactNode }) {
  return (
    <>
      <Poster path={film.posterPath} title={film.title} decorative eager className="mx-auto w-28 rounded-md shadow-soft" />
      {heading}
      {who ? <p className="mt-0.5 text-base">{who}</p> : null}
      <p className="break-words font-display text-xl font-semibold leading-tight">{film.title}</p>
      <FilmFacts film={film} className="mt-1.5 items-center" />
    </>
  )
}

/**
 * A match: what you agreed on, how long it runs and where the disc is (AE10, #355). The first
 * thing on the page, and small enough to be seen whole on a phone, since AL2 (#422).
 *
 * Since AL4 it asks for the one thing left to say: which film it is to be. Agreeing on four and
 * being shown one left nobody having said. The others are under it, each a tap from taking its
 * place.
 */
export function MatchCard({ film, others, who, settleLabel, note, busy, headingRef, onSettle, onKeepPicking, onShow }: {
  film: MovieNightMatch
  /** The other films agreed on. */
  others: MovieNightMatch[]
  /** "You and Mark both picked". */
  who: string
  /** "Watch this tonight", or the day. */
  settleLabel: string
  /** Who has not opened the night yet. */
  note: ReactNode
  busy: boolean
  headingRef: RefObject<HTMLHeadingElement>
  onSettle: () => void
  onKeepPicking: () => void
  onShow: (film: MovieNightMatch) => void
}) {
  return (
    <>
      <div role="status" className={CARD}>
        <Agreed film={film} who={who} heading={<h1 ref={headingRef} tabIndex={-1} className="mt-2.5 font-display text-2xl font-semibold text-success focus:outline-none">It's a match</h1>} />
        {note ? <div className="mt-3">{note}</div> : null}
        <div className="mt-3 space-y-2">
          <Button type="button" className="w-full" onClick={onSettle} disabled={busy}><Popcorn aria-hidden /> {settleLabel}</Button>
          <Button type="button" variant="outline" className="w-full" onClick={onKeepPicking} disabled={busy}>Keep picking</Button>
        </div>
      </div>
      {others.length > 0 ? (
        <section aria-labelledby="agreed-too" className="mt-4">
          <h2 id="agreed-too" className="text-sm font-semibold">You agreed on {others.length === 1 ? 'this' : 'these'} too</h2>
          <ul aria-labelledby="agreed-too" className="-mx-4 mt-2 flex gap-3 overflow-x-auto px-4 pb-2 sm:-mx-6 sm:px-6">
            {others.map((other) => (
              <li key={matchKey(other)} className="w-[4.75rem] shrink-0">
                <button type="button" onClick={() => onShow(other)} className="w-full rounded-md text-center hover:text-primary">
                  <Poster path={other.posterPath} title={other.title} size="w92" decorative className="mx-auto w-14 rounded-sm" />
                  <span className="mt-1 line-clamp-2 text-xs leading-tight"><span className="sr-only">Show </span>{other.title}</span>
                </button>
              </li>
            ))}
          </ul>
        </section>
      ) : null}
    </>
  )
}

/** The film of a night that is over, above its list: the one settled on, or else the match. */
export function EndedFilm({ film, settled, who, busy, onLog }: {
  film: MovieNightMatch
  settled: boolean
  who: string
  busy: boolean
  onLog: () => void
}) {
  return (
    <div className={CARD}>
      <Agreed film={film} who={settled ? null : who} heading={<h2 className="mt-2.5 font-display text-2xl font-semibold text-success">{settled ? 'The film' : "It's a match"}</h2>} />
      <div className="mt-3">
        {film.loggedAt ? <LoggedLine at={film.loggedAt} /> : (
          <Button type="button" className="w-full" onClick={onLog} disabled={busy}><BookCheck aria-hidden /> Log it for everyone</Button>
        )}
      </div>
    </div>
  )
}
