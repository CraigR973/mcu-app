import { useEffect, useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { ArrowLeft } from 'lucide-react'
import { Link, useNavigate, useParams } from 'react-router'
import type { Watchlist } from '@mcu/shared/movie-night'

import { MovieList } from '@/components/movie-list/MovieList'
import { WatchlistForm } from '@/components/watchlists/WatchlistForm'
import { watchlistLine } from '@/components/watchlists/Watchlists'
import { Button } from '@/components/ui/button'
import { StatePanel } from '@/components/ui/state-panel'
import { useAuth } from '@/context/auth'
import { deleteWatchlist, fetchWatchlist, fetchWatchlists, leaveWatchlist, updateWatchlist } from '@/lib/movie-night-api'
import { queryErrorMessage } from '@/lib/query-state'

/** One watchlist: who is on it and its films — AU2 (#475). */
export default function MovieNightWatchlistPage() {
  const { id = '' } = useParams()
  const you = useAuth().profile?.id
  const watchlist = useQuery({ queryKey: ['watchlist', id], queryFn: () => fetchWatchlist(id), refetchOnMount: 'always' })
  // Opening it took "You were added" off Home.
  const queryClient = useQueryClient()
  const { isSuccess } = watchlist
  useEffect(() => {
    if (isSuccess) void queryClient.invalidateQueries({ queryKey: ['needs-you'] })
  }, [isSuccess, id, queryClient])

  return (
    <div className="mx-auto flex max-w-md flex-col space-y-4 px-4 pb-4 pt-4 sm:px-6 lg:pt-6">
      <Link to="/movie-night" className="hidden min-h-11 items-center gap-2 text-sm font-semibold text-muted-foreground hover:text-foreground lg:inline-flex">
        <ArrowLeft className="h-4 w-4" aria-hidden /> Movie night
      </Link>
      {watchlist.data ? (
        <>
          <header>
            <h1 className="break-words font-display text-xl font-semibold leading-tight">{watchlist.data.name}</h1>
            <p className="mt-0.5 text-sm text-muted-foreground">Watchlist · {watchlistLine(watchlist.data, you)}</p>
          </header>
          <MovieList on={{ watchlistId: id }} />
          <div className="space-y-2 border-t border-border pt-3">
            {watchlist.data.canManage ? <Manage watchlist={watchlist.data} you={you} /> : null}
            <Leave watchlist={watchlist.data} />
          </div>
        </>
      ) : watchlist.isError ? (
        <StatePanel
          tone="error"
          title="This watchlist could not be opened"
          description={queryErrorMessage(watchlist.error, 'Try again in a moment.')}
          action={<Button asChild variant="outline"><Link to="/movie-night">Back to movie night</Link></Button>}
        />
      ) : <StatePanel tone="loading" title="Opening the watchlist" />}
    </div>
  )
}

/** For whoever looks after it: its name, who is on it, and deleting it. */
function Manage({ watchlist, you }: { watchlist: Watchlist; you: string | undefined }) {
  const queryClient = useQueryClient()
  const navigate = useNavigate()
  const [open, setOpen] = useState<'change' | 'delete' | null>(null)
  const everyone = useQuery({ queryKey: ['watchlists'], queryFn: fetchWatchlists, enabled: open === 'change' })
  const done = () => {
    void queryClient.invalidateQueries({ queryKey: ['watchlists'] })
    void queryClient.invalidateQueries({ queryKey: ['watchlist', watchlist.id] })
  }
  const change = useMutation({
    mutationFn: (to: { name: string; userIds: string[] }) => updateWatchlist(watchlist.id, to),
    onSuccess: () => { done(); setOpen(null) },
  })
  const remove = useMutation({
    mutationFn: () => deleteWatchlist(watchlist.id),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ['watchlists'] })
      navigate('/movie-night', { replace: true })
    },
  })
  return (
    <div className="space-y-2">
      <div className="grid grid-cols-2 gap-2">
        <Button type="button" variant="outline" className="min-h-11" aria-expanded={open === 'change'} onClick={() => setOpen(open === 'change' ? null : 'change')}>Name and people</Button>
        <Button type="button" variant="outline" className="min-h-11 text-destructive" aria-expanded={open === 'delete'} onClick={() => setOpen(open === 'delete' ? null : 'delete')}>Delete</Button>
      </div>
      {open === 'change' && everyone.data ? (
        <div className="archive-panel p-4">
          <WatchlistForm
            people={everyone.data.people}
            initial={{ name: watchlist.name, userIds: watchlist.people.filter((person) => person.id !== you).map((person) => person.id) }}
            save="Save"
            busy={change.isPending}
            problem={change.isError ? queryErrorMessage(change.error, 'That was not saved.') : null}
            onSave={(name, userIds) => change.mutate({ name, userIds })}
          />
        </div>
      ) : null}
      {open === 'delete' ? (
        <div className="archive-panel space-y-2 p-4">
          <p className="text-sm">It goes for everybody on it.</p>
          <Button type="button" variant="destructive" className="min-h-11 w-full" disabled={remove.isPending} onClick={() => remove.mutate()}>Delete {watchlist.name}</Button>
          {remove.isError ? <p role="alert" className="text-sm text-destructive">{queryErrorMessage(remove.error, 'It was not deleted.')}</p> : null}
        </div>
      ) : null}
    </div>
  )
}

/** For anybody on it — AV2 (#479). */
function Leave({ watchlist }: { watchlist: Watchlist }) {
  const queryClient = useQueryClient()
  const navigate = useNavigate()
  const [open, setOpen] = useState(false)
  const leave = useMutation({
    mutationFn: () => leaveWatchlist(watchlist.id),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ['watchlists'] })
      navigate('/movie-night', { replace: true })
    },
  })
  const alone = watchlist.people.length === 1
  return (
    <>
      <Button type="button" variant="ghost" className="min-h-11 w-full" aria-expanded={open} onClick={() => setOpen(!open)}>Leave this watchlist</Button>
      {open ? (
        <div className="archive-panel space-y-2 p-4">
          <p className="text-sm">
            {alone
              ? 'You’re the only one on it, so it’s deleted.'
              : `Films you added stay on it for the others.${watchlist.canManage ? ' Whoever has been on it longest looks after it next.' : ''}`}
          </p>
          <Button type="button" variant="destructive" className="h-auto min-h-11 w-full whitespace-normal" disabled={leave.isPending} onClick={() => leave.mutate()}>Leave {watchlist.name}</Button>
          {leave.isError ? <p role="alert" className="text-sm text-destructive">{queryErrorMessage(leave.error, 'You are still on it. Try again.')}</p> : null}
        </div>
      ) : null}
    </>
  )
}
