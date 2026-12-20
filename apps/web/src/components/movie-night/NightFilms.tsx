import { useState } from 'react'
import { Check, ChevronDown, Eye } from 'lucide-react'
import { Link } from 'react-router'
import type { MovieNightCandidate } from '@mcu/shared/movie-night'

import { Poster } from '@/components/movies/Poster'
import { ProfileAvatar } from '@/components/ProfileAvatar'
import { imdbUrl, letterboxdUrl } from '@/lib/external-links'
import { filmRowId, runtimeText, whyHere, yearAndRuntime } from '@/lib/night-words'
import { personPath } from '@/lib/people'
import { placeLabel } from '@/lib/place'
import { cn, formatShortDate } from '@/lib/utils'

/** Where a film on the list opens: its page if it has one here, its card if not. */
function filmPath(card: MovieNightCandidate): string | null {
  if (card.movieId) return `/movies/${card.movieId}`
  if (card.tmdbId) return `/films/tmdb/${String(card.tmdbId)}`
  return null
}

/**
 * The one control each film has — Batch V3, snag 4 (#228). "Pick" since AL2 (#422): it was "Add",
 * which on a film's page meant putting the film forward. Tapping again takes the pick back.
 */
function PickToggle({ card, disabled, onToggle }: { card: MovieNightCandidate; disabled: boolean; onToggle: () => void }) {
  const picked = card.myVote === true
  return (
    <button
      type="button"
      onClick={onToggle}
      disabled={disabled}
      aria-pressed={picked}
      className={cn(
        'inline-flex min-h-11 min-w-[5.5rem] shrink-0 items-center justify-center gap-1 rounded-full border px-3 text-sm font-semibold transition-colors disabled:opacity-60',
        picked
          ? 'border-success/40 bg-success/12 text-success hover:bg-success/20'
          : 'border-input bg-background text-foreground hover:border-ring hover:bg-accent/15',
      )}
    >
      {picked ? <Check className="h-4 w-4" aria-hidden /> : null}
      {picked ? 'Picked' : 'Pick'}
      <span className="sr-only"> {card.title}</span>
    </button>
  )
}

/** What the swipe card used to say, opened in the row: "what is this, and have they seen it". */
function FilmDetails({ card, you }: { card: MovieNightCandidate; you: string | undefined }) {
  const facts = [runtimeText(card.runtimeMinutes), card.genres.join(' · ') || null].filter(Boolean).join(' · ')
  const path = filmPath(card)
  const people = card.people ?? []
  const locations = card.locations ?? []
  const hasPlace = locations.some((place) => Boolean(place.location || place.section || place.shelf))
  const imdb = imdbUrl({ imdbId: card.imdbId ?? null })
  return (
    <div className="space-y-2 pb-3 text-sm">
      {facts ? <p className="text-xs text-muted-foreground">{facts}</p> : null}
      {card.overview ? <p className="text-muted-foreground">{card.overview}</p> : null}
      {card.cast.length > 0 ? (
        <p className="text-xs text-muted-foreground">
          <span className="font-semibold text-foreground">Starring</span> {card.cast.join(', ')}
        </p>
      ) : null}
      {people.length > 0 ? (
        <ul className="space-y-1" aria-label="Watch history and personal ratings">
          {people.map((person) => (
            <li key={person.personId} className="text-xs text-muted-foreground">
              {/* AE9 (#355): a face and name open their page; your own opens You. */}
              <Link to={personPath(person.personId, you)} className="font-semibold text-foreground hover:text-primary hover:underline">
                <ProfileAvatar profileId={person.personId} name={person.personName} className="mr-1 h-6 w-6 align-middle" />
                {person.personName}
              </Link>: {person.lastWatchedAt ? `last watched ${formatShortDate(person.lastWatchedAt)}` : 'no watch logged'}
              {' · '}{person.personalRating === null ? 'not rated' : `${String(person.personalRating)}/5`}
            </li>
          ))}
        </ul>
      ) : null}
      {/* Older cached nights carry only the other participants' last watch. */}
      {people.length === 0 && card.watchedBy.length > 0 ? (
        <p className="flex items-start gap-1.5 text-xs text-warning">
          <Eye className="mt-0.5 h-3.5 w-3.5 shrink-0" aria-hidden />
          <span>{card.watchedBy.map((seen) => `${seen.personName} saw this on ${formatShortDate(seen.watchedAt)}`).join(' · ')}</span>
        </p>
      ) : null}
      {locations.length > 0 ? (
        <div className="text-xs text-muted-foreground">
          <p className="font-semibold text-foreground">Our copies</p>
          <ul>{locations.map((place, index) => <li key={index}>{placeLabel(place)}</li>)}</ul>
        </div>
      ) : null}
      {!hasPlace && card.streamingOn.length > 0 ? (
        <p className="text-xs text-muted-foreground">
          <span className="font-semibold text-foreground">Streaming on</span> {card.streamingOn.join(', ')}{' '}
          {card.streamingLink ? <a href={card.streamingLink} target="_blank" rel="noreferrer" className="underline">JustWatch via TMDB</a> : <span className="opacity-80">(JustWatch)</span>}
        </p>
      ) : null}
      {!hasPlace && card.streamingOn.length === 0 ? <p className="text-xs text-muted-foreground">No recorded location or streaming service found.</p> : null}
      {!card.runtimeMinutes ? <p className="text-xs text-muted-foreground">Runtime unavailable.</p> : null}
      <p className="text-xs text-muted-foreground">
        {imdb ? <a href={imdb} target="_blank" rel="noreferrer" className="font-semibold text-primary underline">IMDb</a> : 'IMDb'}: {card.imdbRating == null ? (card.imdbCheckedAt ? 'not rated' : 'score unavailable') : `${String(card.imdbRating)}/10`}
        {card.imdbVotes != null ? ` · ${String(card.imdbVotes)} votes` : ''}
        {card.imdbCheckedAt ? ` · checked ${formatShortDate(card.imdbCheckedAt)}` : ''}
      </p>
      <div className="flex flex-wrap items-center gap-4">
        <a href={letterboxdUrl({ title: card.title, imdbId: card.imdbId ?? null })} target="_blank" rel="noreferrer" className="inline-flex min-h-11 items-center text-xs font-semibold text-primary underline">Letterboxd</a>
        {path ? (
          <Link to={path} className="inline-flex min-h-11 items-center text-xs font-semibold text-primary hover:underline">
            Open its page
          </Link>
        ) : null}
      </div>
    </div>
  )
}

/**
 * A night's films, in one list — AL2 (#422): people's ideas first, the newest at the top, then
 * the ten the night dealt, in the order the API gives them. They were two lists, the first headed
 * "Suggested · 0 films" on every new night.
 *
 * **A title is never cut short**, so a long one takes a second line. Tapping a film opens its
 * details in the row (#228). Your own pick is shown on each film; **nobody else's is** (#157):
 * seeing their answer first changes the game.
 */
export function NightFilms({ cards, you, readOnly, onToggle, label = 'Films to pick from' }: {
  cards: MovieNightCandidate[]
  you: string | undefined
  readOnly: boolean
  onToggle: (card: MovieNightCandidate) => void
  label?: string
}) {
  const [opened, setOpened] = useState<ReadonlySet<string>>(() => new Set())

  function toggleOpen(suggestionId: string) {
    setOpened((current) => {
      const next = new Set(current)
      if (next.has(suggestionId)) next.delete(suggestionId)
      else next.add(suggestionId)
      return next
    })
  }

  return (
    <ul aria-label={label} className="divide-y divide-border border-y border-border">
      {cards.map((card) => {
        const open = opened.has(card.suggestionId)
        const detailsId = `film-details-${card.suggestionId}`
        const facts = yearAndRuntime(card)
        return (
          <li key={card.suggestionId} id={filmRowId(card.suggestionId)}>
            <div className="flex items-center gap-3 py-1.5">
              <button
                type="button"
                onClick={() => toggleOpen(card.suggestionId)}
                aria-expanded={open}
                aria-controls={detailsId}
                className="flex min-w-0 flex-1 items-center gap-3 rounded-md text-left hover:bg-muted/40"
              >
                <Poster path={card.posterPath} title={card.title} size="w92" decorative className="w-11 shrink-0 rounded-sm" />
                <span className="min-w-0 flex-1">
                  <span className="block break-words text-[0.9375rem] font-semibold leading-tight text-foreground">{card.title}</span>
                  <span className="mt-0.5 flex items-center gap-1 text-xs tabular-nums text-muted-foreground">
                    {facts || 'Details'}
                    <ChevronDown className={cn('h-3.5 w-3.5 shrink-0 transition-transform', open && 'rotate-180')} aria-hidden />
                  </span>
                  <span className={cn('mt-0.5 block text-xs', card.suggestedBy ? 'font-semibold text-accent' : 'text-muted-foreground')}>{whyHere(card, you)}</span>
                </span>
              </button>
              <PickToggle card={card} disabled={readOnly} onToggle={() => onToggle(card)} />
            </div>
            <div id={detailsId} hidden={!open}>
              {open ? <FilmDetails card={card} you={you} /> : null}
            </div>
          </li>
        )
      })}
    </ul>
  )
}
