import type { RefObject } from 'react'
import { BookCheck } from 'lucide-react'
import { Link } from 'react-router'
import type { MovieNightParticipant, MovieNightSession, MovieNightSettled } from '@mcu/shared/movie-night'

import { FilmFacts, LoggedLine } from '@/components/movie-night/FilmParts'
import { Poster } from '@/components/movies/Poster'
import { ProfileAvatar } from '@/components/ProfileAvatar'
import { ShareTheLink } from '@/components/ShareTheLink'
import { Button } from '@/components/ui/button'
import { shareNight } from '@/lib/movie-nights'
import { filmHeading, inLine, settledLine, whenWords } from '@/lib/night-stage'
import { othersIn } from '@/lib/night-words'
import { untold, untoldOnNight } from '@/lib/told'
import { cn } from '@/lib/utils'

const TONES = { in: 'font-semibold text-success', warn: 'font-semibold text-warning', quiet: 'text-muted-foreground' }

/**
 * The film is settled — AL4 (#422): what is on, which shelf it is on, who is in, and whether they
 * know. Picking is closed, and anybody who is in can open it again.
 */
export function SettledFilm({ night, settled, you, busy, headingRef, onLog, onChooseAnother, onAsk, onCantMakeIt }: {
  night: MovieNightSession
  settled: MovieNightSettled
  you: string | undefined
  busy: boolean
  headingRef: RefObject<HTMLHeadingElement>
  onLog: () => void
  onChooseAnother: () => void
  onAsk: () => void
  onCantMakeIt: (cant: boolean) => void
}) {
  const { film } = settled
  const me = night.people.find((person) => person.id === you)
  const out = Boolean(me?.cantMakeIt)
  // You first, then whoever is in, then who has yet to say.
  const rank = (person: MovieNightParticipant) => (person.cantMakeIt ? 2 : (person.isIn ?? true) ? 0 : 1)
  const people = [...(me ? [me] : []), ...othersIn(night, you).sort((a, b) => rank(a) - rank(b))]
  const missed = othersIn(night, you).flatMap((person) => (!person.cantMakeIt && untold(person.told) ? [{ person, told: person.told }] : []))
  return (
    <div className="space-y-5">
      <section aria-labelledby="the-film" className="space-y-3">
        <h1 id="the-film" ref={headingRef} tabIndex={-1} className="font-display text-xl font-semibold leading-tight focus:outline-none">{filmHeading(night)}</h1>
        <div className="archive-panel flex items-center gap-4 p-4">
          <Poster path={film.posterPath} title={film.title} decorative eager className="w-28 shrink-0 rounded-md shadow-soft" />
          <div className="min-w-0 space-y-1.5">
            <h2 className="break-words font-display text-2xl font-semibold leading-tight">{film.title}</h2>
            <FilmFacts film={film} />
            {film.movieId ? <Link to={`/movies/${film.movieId}`} className="list-link inline-flex min-h-11 items-center text-sm font-semibold text-primary hover:underline">About the film</Link> : null}
          </div>
        </div>
      </section>

      {out ? (
        <div className="space-y-2">
          <p className="text-sm">You said you can’t make it {whenWords(night)}.</p>
          <Button type="button" className="w-full" onClick={() => onCantMakeIt(false)} disabled={busy}>I can make it after all</Button>
        </div>
      ) : null}

      <section aria-labelledby="whos-in" className="space-y-2">
        <div className="flex items-center justify-between gap-3">
          <h2 id="whos-in" className="section-heading text-lg">Who’s in</h2>
          <button type="button" onClick={onAsk} disabled={busy} className="inline-flex min-h-11 items-center text-sm font-semibold text-primary hover:underline">Ask someone</button>
        </div>
        <div className="archive-panel overflow-hidden">
          <ul className="divide-y divide-border">
            {people.map((person) => {
              const line = inLine(person, you)
              return (
                <li key={person.id} className="flex min-h-12 items-center gap-3 px-4 py-2 text-sm">
                  <ProfileAvatar profileId={person.id} name={person.displayName} className={cn('h-8 w-8', person.cantMakeIt && 'opacity-60')} />
                  <span className="min-w-0 flex-1 truncate font-semibold">{person.id === you ? 'You' : person.displayName}</span>
                  <span className={cn('shrink-0 text-right', TONES[line.tone])}>{line.words}</span>
                </li>
              )
            })}
          </ul>
          {missed.length > 0 ? (
            <div className="space-y-2 px-4 pb-4 text-xs text-muted-foreground">
              {missed.map(({ person, told }) => <p key={person.id}>{untoldOnNight(told, person.displayName)}</p>)}
              <ShareTheLink share={() => shareNight(night)} />
            </div>
          ) : null}
        </div>
        <p className="text-sm text-muted-foreground">{settledLine(night, you)}</p>
      </section>

      <div className="space-y-1 pb-4">
        {film.loggedAt ? <LoggedLine at={film.loggedAt} /> : out ? null : (
          <Button type="button" variant="outline" className="w-full" onClick={onLog} disabled={busy}><BookCheck aria-hidden /> Log it for everyone</Button>
        )}
        {out ? null : (
          <div className="flex justify-center gap-x-1">
            {film.loggedAt ? null : <Button type="button" variant="ghost" onClick={onChooseAnother} disabled={busy}>Choose another film</Button>}
            <Button type="button" variant="ghost" onClick={() => onCantMakeIt(true)} disabled={busy}>Can’t make it</Button>
          </div>
        )}
      </div>
    </div>
  )
}
