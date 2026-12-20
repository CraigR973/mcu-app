import { ChevronRight, Popcorn } from 'lucide-react'
import { Link } from 'react-router'

import { Poster } from '@/components/movies/Poster'
import type { NightRow } from '@/lib/night-rows'

/** One movie night on their tab, as a cinema trip's card is drawn beside it — AL5 (#422). */
export function NightCard({ id, row }: { id: string; row: NightRow }) {
  return (
    <Link to={`/movie-night/${id}`} className="flex min-h-14 items-center gap-3 py-3 text-foreground hover:text-primary">
      {row.film ? (
        <Poster path={row.film.posterPath} title={row.film.title} size="w92" decorative className="h-16 w-11 shrink-0 rounded-sm border border-border" />
      ) : (
        <span aria-hidden className="flex h-16 w-11 shrink-0 items-center justify-center rounded-sm bg-primary/15 text-primary"><Popcorn className="size-5" /></span>
      )}
      <span className="min-w-0 flex-1 space-y-0.5">
        <span className="block break-words font-display text-base font-semibold leading-tight">{row.title}</span>
        <span className="block text-sm text-muted-foreground">{row.line}</span>
        {row.warning ? <span className="block text-xs font-semibold text-warning">{row.warning}</span> : null}
        {row.asks ? <span className="block text-xs font-semibold text-primary">{row.asks}</span> : null}
      </span>
      <ChevronRight aria-hidden className="size-4 shrink-0 text-muted-foreground" />
    </Link>
  )
}
