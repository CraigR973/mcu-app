import { Popcorn } from 'lucide-react'
import { Link } from 'react-router'

import { Poster } from '@/components/movies/Poster'
import { Button } from '@/components/ui/button'
import type { NeedsYouRowData } from '@/lib/needs-you'

/** A movie night somebody asked you to, until you open it — AL3 (#422): who asked, when, who else,
 *  how many films, and the way in. */
export function NightInviteRow({ row }: { row: NeedsYouRowData }) {
  const posters = row.posters ?? []
  return (
    <div className="py-3">
      <div className="flex items-center gap-3">
        {posters.length > 0 ? (
          <span aria-hidden className="flex shrink-0">
            {posters.map((path, place) => (
              <Poster key={path} path={path} title="" size="w92" decorative className={`h-[3.75rem] w-10 rounded-sm border border-border ${place > 0 ? '-ml-[1.375rem]' : ''}`} />
            ))}
          </span>
        ) : (
          <span aria-hidden className="flex size-10 shrink-0 items-center justify-center rounded-full bg-primary/15 text-primary"><Popcorn className="size-5" /></span>
        )}
        <span className="min-w-0 flex-1">
          <span className="block break-words text-sm font-semibold">{row.title}</span>
          <span className="mt-0.5 block text-xs text-muted-foreground">{row.detail}</span>
        </span>
      </div>
      <Button asChild className="mt-3 w-full"><Link to={row.to ?? '/movie-night'}>Pick films</Link></Button>
    </div>
  )
}
