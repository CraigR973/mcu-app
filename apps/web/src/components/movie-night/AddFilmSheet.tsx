import { Loader2 } from 'lucide-react'

import { NightSheet } from '@/components/movie-night/NightSheet'
import { Poster } from '@/components/movies/Poster'
import SearchBar from '@/components/SearchBar'
import { Button } from '@/components/ui/button'
import type { BeyondResult, MovieListItem } from '@/lib/api'
import type { useLuckyDeck } from '@/lib/lucky-deck'
import type { FilmForNight } from '@/lib/movie-night-api'
import { yearAndRuntime } from '@/lib/night-words'
import { queryErrorMessage } from '@/lib/query-state'
import { formatShortDate } from '@/lib/utils'

/** A film as a night takes it, and the title to say it by. */
export interface FilmToAdd {
  title: string
  input: FilmForNight
}

/** A film with a page here goes on by its page, so its row can say who has seen it; any other by
 *  its TMDB id, with its title and poster, as there is no row to read them from later. */
function fromBeyond(item: BeyondResult): FilmToAdd {
  return {
    title: item.title,
    input: item.movieId
      ? { movieId: item.movieId }
      : { tmdbId: item.tmdbId, title: item.title, year: item.year, posterPath: item.posterPath },
  }
}

function luckyLine(film: MovieListItem): string {
  const seen = film.lastWatchedAt ? `You saw it ${formatShortDate(film.lastWatchedAt)}` : 'Not in your diary'
  return [seen, ...film.locations.map((place) => place.label)].join(' · ')
}

/**
 * The one way to add a film to a night — AL2 (#422). The app's own search, any film and not only
 * the shelf's (#157), and under it a film dealt from the shelf within the night's filters, for
 * when nobody can think of one (AA6's Feeling lucky). They were two panels above the list, which
 * is why a night opened with no film on the screen.
 *
 * The deal belongs to the page, not to the sheet: closed and opened again, a run goes on, and
 * never deals a film twice.
 */
export function AddFilmSheet({ deck, adding, error, onAdd, onClose }: {
  deck: ReturnType<typeof useLuckyDeck>
  /** The title on its way to the list, while it is. */
  adding: string | null
  error: string | null
  onAdd: (film: FilmToAdd) => void
  onClose: () => void
}) {
  const { film, draw, exhausted } = deck
  const busy = adding !== null || draw.isPending
  return (
    <NightSheet tall title="Add a film" detail="Tap a film to add it. Your idea goes to the top of everyone’s list and counts as your pick." onClose={onClose}>
      <SearchBar
        global={false}
        label="Search for a film to add"
        placeholder="Search any film"
        onPickOwned={(item) => onAdd({ title: item.title, input: { movieId: item.id } })}
        onPickBeyond={(item) => onAdd(fromBeyond(item))}
      />
      {adding ? (
        <p role="status" className="mt-3 flex items-center gap-2 text-sm text-muted-foreground">
          <Loader2 className="h-4 w-4 animate-spin" aria-hidden /> Adding {adding}
        </p>
      ) : null}
      {error ? <p role="alert" className="mt-3 text-sm text-destructive">{error}</p> : null}

      <section aria-labelledby="lucky-heading" className="mt-6">
        <h3 id="lucky-heading" className="font-display text-lg font-semibold">Can’t think of one?</h3>
        <div aria-live="polite" aria-busy={draw.isPending} className="mt-2">
          {film ? (
            <div className="flex items-center gap-3 border-y border-border py-2">
              <Poster key={film.id} path={film.posterPath} title={film.title} size="w92" decorative className="w-12 shrink-0 self-start rounded-sm" />
              <div className="min-w-0 flex-1">
                <h4 className="font-semibold leading-tight">{film.title}</h4>
                <p className="mt-0.5 text-xs text-muted-foreground">{yearAndRuntime(film)}</p>
                <p className="text-xs text-muted-foreground">{luckyLine(film)}</p>
              </div>
            </div>
          ) : exhausted ? (
            <p className="text-sm text-muted-foreground">That’s every film on the shelf that fits this night.</p>
          ) : draw.isPending ? (
            <p className="text-sm text-muted-foreground">Finding one on the shelf…</p>
          ) : null}
        </div>
        {draw.isError ? <p role="alert" className="mt-2 text-sm text-destructive">{queryErrorMessage(draw.error, 'Could not find another. Try again.')}</p> : null}
        <div className="mt-3 grid grid-cols-2 gap-2">
          {exhausted ? (
            <Button type="button" variant="outline" disabled={busy} onClick={deck.restart}>Start again</Button>
          ) : (
            <Button type="button" variant="outline" disabled={busy} onClick={() => deck.deal()}>
              {draw.isPending ? 'Looking…' : draw.isError ? 'Try again' : 'Another'}
            </Button>
          )}
          {film ? (
            <Button type="button" disabled={busy} onClick={() => onAdd({ title: film.title, input: { movieId: film.id } })}>
              Add<span className="sr-only"> {film.title}</span>
            </Button>
          ) : null}
        </div>
      </section>
    </NightSheet>
  )
}
