import { useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { Loader2, RefreshCw } from 'lucide-react'
import type { CompletionRefresh, CompletionSet } from '@mcu/shared'

import { useInPlaceScroll } from '@/hooks/useInPlaceScroll'
import { Button } from '@/components/ui/button'
import { CompletionSetPanel } from '@/components/insights/CompletionSetPanel'
import { StatePanel } from '@/components/ui/state-panel'
import { useAuth } from '@/context/auth'
import {
  completionCountLabel,
  fetchCompletionInsights,
  posterUrl,
  refreshCompletionSets,
  setTypeLabel,
} from '@/lib/api'
import { listState, queryErrorMessage } from '@/lib/query-state'
import { cn, formatDate } from '@/lib/utils'

function initials(name: string): string {
  return name.split(/\s+/).filter(Boolean).slice(0, 2).map((part) => part[0]).join('').toUpperCase()
}

function SetRow({ set, onOpen }: { set: CompletionSet; onOpen: () => void }) {
  return (
    <li>
      <button
        type="button"
        onClick={onOpen}
        className="w-full rounded-lg border border-border bg-card p-3 text-left transition-colors hover:border-primary/40"
      >
        <div className="flex items-center justify-between gap-3">
          <div className="flex min-w-0 items-center gap-2">
            {set.personProfilePath ? (
              <img src={posterUrl(set.personProfilePath, 'w185')} alt="" className="h-9 w-9 rounded-full object-cover" />
            ) : (
              <div aria-hidden className="flex h-9 w-9 shrink-0 items-center justify-center rounded-full bg-muted text-xs font-semibold text-muted-foreground">{initials(set.setName)}</div>
            )}
            <span className="truncate font-medium text-foreground">{set.setName}</span>
          </div>
          <span className="shrink-0 text-xs text-muted-foreground">
            {completionCountLabel(set)}
          </span>
        </div>
        <div role="progressbar" aria-label={`${set.setName} completion`} aria-valuemin={0} aria-valuemax={100} aria-valuenow={set.percentComplete} className="my-2 h-1.5 w-full overflow-hidden rounded-full bg-muted">
          <div
            className={cn(
              'h-full rounded-full',
              set.percentComplete === 100 ? 'bg-primary' : 'bg-warning',
            )}
            style={{ width: `${String(set.percentComplete)}%` }}
          />
        </div>
        <p className="text-xs text-muted-foreground">
          {setTypeLabel(set.setType)} · {set.missingCount} missing · {set.percentComplete}%
        </p>
      </button>
    </li>
  )
}

/**
 * AS8 (CT60-01): what the refresh did with films that are owned. Films still missing with no
 * reason come first, since those are a fault; then, folded, each film a rule left out. Billed
 * below the top ten, or credited for another job, is the ordinary case and is not listed.
 */
function WhatWasLeftOut({ result }: { result: CompletionRefresh }) {
  const said = result.dropped.filter((film) => film.reason !== 'job' && film.reason !== 'billing')
  const named = (film: { title: string; year: number | null }) =>
    film.year === null ? film.title : `${film.title} (${String(film.year)})`
  return (
    <>
      {result.missing.length > 0 ? (
        <div className="w-full text-sm text-foreground">
          <p>You own these, but their set still does not have them:</p>
          <ul className="mt-1 space-y-1 text-muted-foreground">
            {result.missing.map((film) => (
              <li key={film.tmdbId}>
                {named(film)}: {film.sets.join(', ')}
              </li>
            ))}
          </ul>
        </div>
      ) : null}
      {said.length > 0 ? (
        <details className="w-full text-sm text-muted-foreground">
          <summary className="list-link flex min-h-11 cursor-pointer items-center text-primary">
            {said.length === 1 ? '1 film you own was left out, and why' : `${String(said.length)} films you own were left out, and why`}
          </summary>
          <ul className="space-y-1">
            {said.map((film) => (
              <li key={`${film.setType}:${film.setName}:${String(film.tmdbId)}`}>
                <span className="text-foreground">{named(film)}</span>, {film.setName}: {film.why}
              </li>
            ))}
          </ul>
        </details>
      ) : null}
    </>
  )
}

/**
 * §11.2's Completion Insights — "≥ 20 sets with owned/missing counts".
 *
 * A section of the merged Home since Batch S3, where it was a page of its own. It is the
 * one part of the three that was never thin: 40 real sets against a Home whose other
 * three sections were all empty, which is half of why the merge is worth doing.
 *
 * **Renders nothing at all when there are no sets** — snag 5's rule for the merged page.
 * The previous page showed an empty-state panel here; on a page assembled from four
 * sections, four such panels *are* the emptiness Craig reported.
 */
export function CompletionSets({ onOpenChange }: { onOpenChange?: (open: boolean) => void }) {
  const { profile } = useAuth()
  const queryClient = useQueryClient()
  const [openSetId, setOpenSetId] = useState<string | null>(null)
  const [filter, setFilter] = useState<string>('')

  const insightsQuery = useQuery({
    queryKey: ['completion-insights', filter],
    queryFn: () => fetchCompletionInsights(filter || undefined),
  })
  const sets = insightsQuery.data?.items ?? []
  const state = listState(insightsQuery, sets.length === 0)

  const refresh = useMutation({
    mutationFn: () => refreshCompletionSets(false),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ['completion-insights'] })
      void queryClient.invalidateQueries({ queryKey: ['completion-set'] })
      // AS8: the refresh brings Home's row about films missing from the sets up to date.
      void queryClient.invalidateQueries({ queryKey: ['attention'] })
    },
  })

  // AF4 (#372): a set opens at its top, and closing it puts the list back where it was.
  const openInPlace = useInPlaceScroll(setOpenSetId, openSetId)
  function open(id: string | null) {
    openInPlace(id)
    onOpenChange?.(id !== null)
  }

  if (openSetId !== null) {
    return <CompletionSetPanel setId={openSetId} onBack={() => open(null)} />
  }

  // Hidden rather than rendered empty. An admin who has never refreshed still needs the
  // button, so only a viewer loses the section entirely — for them there is nothing here
  // and nothing they could do about it.
  const isAdmin = profile?.role === 'admin'
  if (state === 'empty' && !isAdmin) return null
  if (state === 'loading') return <StatePanel compact tone="loading" title="Loading completion sets" />
  if (state === 'offline') {
    return (
      <StatePanel
        compact
        tone="offline"
        title="Completion sets are not cached here"
        description="Reconnect to load them on this device."
      />
    )
  }
  if (state === 'error') {
    return (
      <StatePanel
        compact
        tone="error"
        title="Completion sets are unavailable"
        description={queryErrorMessage(insightsQuery.error, 'Could not load the insights.')}
      />
    )
  }

  return (
    <div className="space-y-3">
      {isAdmin ? (
        <div className="flex flex-wrap items-center gap-2">
          <Button
            type="button"
            size="sm"
            variant="outline"
            disabled={refresh.isPending}
            onClick={() => refresh.mutate()}
          >
            {refresh.isPending ? (
              <Loader2 className="h-4 w-4 animate-spin" />
            ) : (
              <RefreshCw className="h-4 w-4" />
            )}
            Refresh from TMDB
          </Button>
          {refresh.isError ? (
            <p className="text-sm text-destructive">
              {queryErrorMessage(refresh.error, 'The refresh could not be run.')}
            </p>
          ) : null}
          {refresh.isSuccess ? (
            <p className="text-sm text-muted-foreground">
              Refreshed — {refresh.data.created} new, {refresh.data.updated} updated,{' '}
              {refresh.data.unchanged} unchanged
              {refresh.data.errors.length > 0
                ? `, ${String(refresh.data.errors.length)} failed`
                : ''}
              .
            </p>
          ) : null}
          {refresh.isSuccess ? <WhatWasLeftOut result={refresh.data} /> : null}
        </div>
      ) : null}

      {state === 'empty' ? (
        <p className="text-sm text-muted-foreground">
          No completion sets yet. Refresh from TMDB to build them from the collection&rsquo;s
          own credits.
        </p>
      ) : (
        <>
          <div className="flex gap-1">
            {[
              { value: '', label: 'All' },
              { value: 'director', label: 'Directors' },
              { value: 'actor', label: 'Actors' },
            ].map((option) => (
              <button
                key={option.value}
                type="button"
                onClick={() => setFilter(option.value)}
                className={cn(
                  'touch-target min-h-11 rounded-md px-3 text-sm font-semibold transition-colors',
                  filter === option.value
                    ? 'bg-primary/10 text-primary'
                    : 'text-muted-foreground hover:bg-muted',
                )}
                aria-pressed={filter === option.value}
              >
                {option.label}
              </button>
            ))}
          </div>

          <p className="text-xs text-muted-foreground">
            {sets.length} sets
            {insightsQuery.data?.oldestRefresh
              ? ` · oldest refreshed ${formatDate(insightsQuery.data.oldestRefresh)}`
              : ''}
          </p>
          <ul className="grid gap-2 sm:grid-cols-2">
            {sets.map((set) => (
              <SetRow key={set.id} set={set} onOpen={() => open(set.id)} />
            ))}
          </ul>
        </>
      )}
    </div>
  )
}
