import { useState } from 'react'
import { useMutation, useQueryClient, type UseQueryResult } from '@tanstack/react-query'
import { ChevronRight, ListPlus, Loader2 } from 'lucide-react'
import { Link, useNavigate } from 'react-router'
import type { Watchlist, WatchlistList } from '@mcu/shared/movie-night'

import { WatchlistForm } from '@/components/watchlists/WatchlistForm'
import { Button } from '@/components/ui/button'
import { StatePanel } from '@/components/ui/state-panel'
import { useAuth } from '@/context/auth'
import { createWatchlist } from '@/lib/movie-night-api'
import { listNames } from '@/lib/people'
import { queryErrorMessage } from '@/lib/query-state'

/** "You and Mark · 32 films" */
export function watchlistLine(watchlist: Watchlist, you: string | undefined): string {
  const names = watchlist.people.map((person) => (person.id === you ? 'You' : person.displayName))
  return `${listNames(names)} · ${String(watchlist.films)} film${watchlist.films === 1 ? '' : 's'}`
}

/** The reader's watchlists on the movie night tab, and a way to make one (AU2, #475). The tab reads
 *  them, as it draws this only once they have answered (#481). */
export function Watchlists({ watchlists }: { watchlists: UseQueryResult<WatchlistList> }) {
  const you = useAuth().profile?.id
  const navigate = useNavigate()
  const queryClient = useQueryClient()
  const [making, setMaking] = useState(false)
  const create = useMutation({
    mutationFn: ({ name, userIds }: { name: string; userIds: string[] }) => createWatchlist(name, userIds),
    onSuccess: (made) => {
      void queryClient.invalidateQueries({ queryKey: ['watchlists'] })
      navigate(`/movie-night/watchlists/${made.id}`)
    },
  })
  const items = watchlists.data?.items ?? []
  return (
    <section aria-labelledby="watchlists" className="space-y-2">
      <h2 id="watchlists" className="section-heading">Watchlists</h2>
      {watchlists.isError && !watchlists.data ? (
        <StatePanel compact tone="error" title="Watchlists could not be loaded" description={queryErrorMessage(watchlists.error, 'Try again in a moment.')} />
      ) : null}
      {items.length > 0 ? (
        <ul aria-labelledby="watchlists" className="archive-panel divide-y divide-border px-4">
          {items.map((watchlist) => (
            <li key={watchlist.id}>
              <Link to={`/movie-night/watchlists/${watchlist.id}`} className="flex min-h-14 items-center gap-3 py-3 text-foreground hover:text-primary">
                <span className="min-w-0 flex-1">
                  <span className="block break-words font-semibold">{watchlist.name}</span>
                  <span className="block text-xs text-muted-foreground">{watchlistLine(watchlist, you)}</span>
                </span>
                <ChevronRight aria-hidden className="size-4 shrink-0 text-muted-foreground" />
              </Link>
            </li>
          ))}
        </ul>
      ) : null}
      <Button type="button" variant="outline" className="w-full" aria-expanded={making} onClick={() => setMaking(!making)}>
        <ListPlus aria-hidden /> New watchlist
      </Button>
      {!making ? null : watchlists.data ? (
        <div className="archive-panel p-4">
          <WatchlistForm
            people={watchlists.data.people}
            save="Make the watchlist"
            busy={create.isPending}
            problem={create.isError ? queryErrorMessage(create.error, 'The watchlist could not be made.') : null}
            onSave={(name, userIds) => create.mutate({ name, userIds })}
          />
        </div>
      ) : <p className="flex items-center gap-2 text-sm text-muted-foreground"><Loader2 className="h-4 w-4 animate-spin" aria-hidden />One moment</p>}
    </section>
  )
}
