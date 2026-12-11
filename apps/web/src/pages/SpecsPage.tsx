import { useState } from 'react'
import { type QueryClient, useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { AlertTriangle, Check, ChevronDown, ExternalLink, Loader2, Play, RotateCcw, SkipForward } from 'lucide-react'
import { Link } from 'react-router'

import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { PageHeader } from '@/components/ui/page-header'
import { StatePanel } from '@/components/ui/state-panel'
import {
  acceptSpecPage,
  fetchSkippedSpecs,
  fetchSpecBackfill,
  fetchSpecQueue,
  reopenSpecDisc,
  skipSpecDisc,
  startSpecBatch,
  takeShelfStandard,
  type SpecBackfill,
  type SpecBatchStart,
  type SpecCandidate,
  type SpecQueueItem,
} from '@/lib/api'
import { listState, queryErrorMessage } from '@/lib/query-state'
import { cn, formatShortDate } from '@/lib/utils'

const COUNT = new Intl.NumberFormat('en-GB')
const FORMAT_NAMES: Record<string, string> = { '4k_uhd': '4K', blu_ray: 'Blu-ray' }

const NOT_STARTED: Record<Exclude<SpecBatchStart['outcome'], 'started'>, string> = {
  running: 'A batch is already running.',
  halted: 'The Blu-ray.com integration is halted, so nothing was started.',
  nothing_due: 'Nothing to search for or fetch right now.',
}

const RUN_STATES: Record<string, string> = {
  running: 'Running',
  finished: 'Finished',
  budget_spent: 'Stopped at its budget',
  stopped: 'Stopped early',
  halted: 'Halted',
  abandoned: 'Stopped without finishing',
}

function Coverage({ backfill }: { backfill: SpecBackfill }) {
  const { coverage, run } = backfill
  const rows: Array<[string, number]> = [
    ['Waiting to be fetched', coverage.accepted],
    ['Need you', coverage.needsYou + coverage.noMatch],
    ['Skipped', coverage.skipped],
    ['Not searched yet', coverage.notSearched],
  ]
  return (
    <section className="archive-panel space-y-3 p-4 sm:p-5" aria-labelledby="specs-coverage-heading">
      <h2 id="specs-coverage-heading" className="metadata-label">Coverage</h2>
      <p className="font-display text-2xl font-semibold text-foreground">
        {COUNT.format(coverage.withSpecs)} of {COUNT.format(coverage.discs)} discs have specs
      </p>
      <dl className="grid grid-cols-2 gap-x-4 gap-y-1 text-sm">
        {rows.map(([label, value]) => (
          <div key={label} className="contents">
            <dt className="text-muted-foreground">{label}</dt>
            <dd className="text-right font-semibold tabular-nums text-foreground">{COUNT.format(value)}</dd>
          </div>
        ))}
      </dl>
      <p className="text-xs text-muted-foreground">
        Brave searches this month: {COUNT.format(backfill.searchesThisMonth)} of {COUNT.format(backfill.monthlyCeiling)}.
        Each batch searches up to {backfill.searchesPerRun} discs and fetches up to {backfill.fetchesPerRun} pages.
      </p>
      {run ? (
        <p className="text-xs text-muted-foreground">
          Last batch, {formatShortDate(run.startedAt)}: {RUN_STATES[run.status] ?? run.status}.{' '}
          {run.searched} searched, {run.accepted} accepted, {run.queued + run.noMatch} for you, {run.applied} specs saved
          {run.restored ? `, ${String(run.restored)} restored from 10 Sep` : ''}.
          {run.lastError ? ` ${run.lastError}` : ''}
        </p>
      ) : null}
    </section>
  )
}

/** What a page is, in a line: "Indicator · 2 May 2011 · Blu-ray". */
function pageFacts(page: SpecCandidate): string {
  return [
    page.label,
    page.released ? formatShortDate(page.released) : null,
    page.formatLabel,
    page.country && page.country !== 'United Kingdom' ? page.country : null,
  ]
    .filter(Boolean)
    .join(' · ')
}

function pageOrder(page: SpecCandidate): number {
  return page.standard ? 0 : page.packaging ? 2 : 1
}

function pageName(page: SpecCandidate): string {
  return page.standard ? 'Standard' : (page.edition ?? 'Special edition')
}

/**
 * One offered page. A page that matches the film, format and the UK says what it is; any
 * other page keeps its full title, which names the film and country it is for.
 */
function PageOption({
  page,
  filmTitle,
  busy,
  onUse,
}: {
  page: SpecCandidate
  filmTitle: string
  busy: boolean
  onUse: (url: string) => void
}) {
  const facts = pageFacts(page)
  return (
    <li className="flex items-start justify-between gap-3 py-2.5 first:pt-0 last:pb-0">
      <div className="min-w-0 space-y-0.5">
        <p className={page.matches ? 'text-sm font-semibold text-foreground' : 'text-sm leading-5 text-foreground'}>
          {page.matches ? pageName(page) : page.title}
        </p>
        {facts ? <p className="text-xs text-muted-foreground">{facts}</p> : null}
        {page.origin === 'restored' ? <Badge tone="warning">Used on 10 Sep</Badge> : null}
        <a
          href={page.url}
          target="_blank"
          rel="noopener noreferrer"
          className="inline-flex min-h-8 items-center gap-1 text-xs font-medium text-primary underline-offset-2 hover:underline"
          aria-label={`Open ${page.title} on Blu-ray.com for ${filmTitle}`}
        >
          Open <ExternalLink className="h-3 w-3" aria-hidden />
        </a>
      </div>
      <Button type="button" size="sm" variant="secondary" className="shrink-0" disabled={busy} onClick={() => onUse(page.url)}>
        <Check aria-hidden /> Use this page
      </Button>
    </li>
  )
}

function refreshSpecs(queryClient: QueryClient) {
  void queryClient.invalidateQueries({ queryKey: ['spec-queue'] })
  void queryClient.invalidateQueries({ queryKey: ['spec-backfill'] })
  void queryClient.invalidateQueries({ queryKey: ['spec-skipped'] })
}

function QueueCard({ item }: { item: SpecQueueItem }) {
  const queryClient = useQueryClient()
  const [pasted, setPasted] = useState('')
  const refresh = () => refreshSpecs(queryClient)
  const accept = useMutation({ mutationFn: (url: string) => acceptSpecPage(item.lookupId, url), onSuccess: refresh })
  const skip = useMutation({ mutationFn: () => skipSpecDisc(item.lookupId), onSuccess: refresh })
  const busy = accept.isPending || skip.isPending
  const failure = accept.error ?? skip.error
  // The standard release first, then other editions, then SteelBooks and the like.
  const matching = item.candidates
    .filter((candidate) => candidate.matches)
    .sort((a, b) => pageOrder(a) - pageOrder(b))
  const others = item.candidates.filter((candidate) => !candidate.matches)
  return (
    <article className="archive-panel space-y-3 p-4" aria-labelledby={`spec-${item.lookupId}`}>
      <div>
        <h3 id={`spec-${item.lookupId}`} className="font-display text-lg font-semibold text-foreground">
          <Link to={`/movies/${item.movieId}`} className="hover:text-primary">{item.filmTitle}</Link>
        </h3>
        <p className="text-xs text-muted-foreground">
          {[item.year ? String(item.year) : 'No year', FORMAT_NAMES[item.formatCode] ?? item.formatCode, item.location]
            .filter(Boolean)
            .join(' · ')}
        </p>
      </div>
      {item.note ? <p className="text-sm leading-6 text-muted-foreground">{item.note}</p> : null}
      {matching.length > 0 ? (
        <ul className="divide-y divide-border" aria-label={`UK pages for ${item.filmTitle}`}>
          {matching.map((page) => (
            <PageOption key={page.url} page={page} filmTitle={item.filmTitle} busy={busy} onUse={(url) => accept.mutate(url)} />
          ))}
        </ul>
      ) : null}
      {others.length > 0 ? (
        <details className="rounded-md border border-border px-3 py-2">
          <summary className="min-h-8 cursor-pointer py-1 text-sm text-muted-foreground">
            {others.length} other {others.length === 1 ? 'page' : 'pages'}: another film, format or country
          </summary>
          <ul className="mt-2 divide-y divide-border">
            {others.map((page) => (
              <PageOption key={page.url} page={page} filmTitle={item.filmTitle} busy={busy} onUse={(url) => accept.mutate(url)} />
            ))}
          </ul>
        </details>
      ) : null}
      <form
        className="space-y-2 border-t border-border pt-3"
        onSubmit={(event) => {
          event.preventDefault()
          if (pasted.trim()) accept.mutate(pasted.trim())
        }}
      >
        <input
          type="url"
          inputMode="url"
          className="form-control w-full"
          placeholder="Paste a Blu-ray.com link"
          aria-label={`Blu-ray.com link for ${item.filmTitle}`}
          value={pasted}
          onChange={(event) => setPasted(event.target.value)}
        />
        <div className="flex flex-wrap gap-2">
          <Button type="submit" size="sm" variant="secondary" disabled={busy || !pasted.trim()}>
            Use link
          </Button>
          <Button type="button" size="sm" variant="ghost" disabled={busy} onClick={() => skip.mutate()}>
            <SkipForward aria-hidden /> No UK page
          </Button>
        </div>
      </form>
      {failure ? (
        <p role="alert" className="text-sm text-destructive-text">
          {queryErrorMessage(failure, 'That choice could not be saved.')}
        </p>
      ) : null}
    </article>
  )
}

/**
 * A shelf's tap (AI2, #406): the discs on it whose only other UK pages are SteelBooks and the
 * like take their standard release together, once the person has seen the list.
 */
function ShelfTap({ items, label }: { items: SpecQueueItem[]; label: string }) {
  const queryClient = useQueryClient()
  const [checking, setChecking] = useState(false)
  const picks = items.flatMap((item) => {
    const page = item.candidates.find((candidate) => candidate.url === item.standardUrl)
    return item.standardUrl && page ? [{ item, page }] : []
  })
  const take = useMutation({
    mutationFn: () => takeShelfStandard(picks.map(({ item, page }) => ({ lookupId: item.lookupId, url: page.url }))),
    onSuccess: () => {
      setChecking(false)
      refreshSpecs(queryClient)
    },
  })
  const left = take.data?.left ?? []
  if (picks.length === 0 && left.length === 0) return null
  const count = picks.length
  return (
    <section className="space-y-2 rounded-md border border-border bg-muted/40 p-3" aria-label={`Standard releases on ${label}`}>
      {count > 0 ? (
        <p className="text-sm leading-6 text-foreground">
          {count === 1 ? '1 disc here has' : `${String(count)} discs here have`} one standard UK release, and every other UK
          page is a SteelBook or other packaging.
        </p>
      ) : null}
      {count > 0 && !checking ? (
        <Button type="button" size="sm" variant="secondary" onClick={() => setChecking(true)}>
          {count === 1 ? 'Check it' : `Check the ${String(count)}`}
        </Button>
      ) : null}
      {count > 0 && checking ? (
        <>
          <ul className="space-y-1 text-sm text-foreground">
            {picks.map(({ item, page }) => (
              <li key={item.lookupId}>
                <span className="font-semibold">{item.filmTitle}</span>
                {item.year ? ` (${String(item.year)})` : ''}: {[pageName(page), pageFacts(page)].filter(Boolean).join(' · ')}
              </li>
            ))}
          </ul>
          <p className="text-xs text-muted-foreground">If one of these is a SteelBook on the shelf, pick it on its card instead.</p>
          <div className="flex flex-wrap gap-2">
            <Button type="button" size="sm" disabled={take.isPending} onClick={() => take.mutate()}>
              {take.isPending ? <Loader2 className="animate-spin" aria-hidden /> : <Check aria-hidden />}
              {count === 1 ? 'Take the standard release' : `Take all ${String(count)} standard releases`}
            </Button>
            <Button type="button" size="sm" variant="ghost" disabled={take.isPending} onClick={() => setChecking(false)}>
              Not now
            </Button>
          </div>
        </>
      ) : null}
      {left.length > 0 ? (
        <p className="text-xs text-muted-foreground">
          {left.length === 1 ? '1 disc was' : `${String(left.length)} discs were`} left as they were: {left[0].reason}
        </p>
      ) : null}
      {take.isError ? (
        <p role="alert" className="text-sm text-destructive-text">
          {queryErrorMessage(take.error, 'The standard releases could not be taken.')}
        </p>
      ) : null}
    </section>
  )
}

/** Discs marked as having no UK page, by a person or the second search, each of which can be put back. */
function NoUkPageList({ count }: { count: number }) {
  const queryClient = useQueryClient()
  const [open, setOpen] = useState(false)
  const skipped = useQuery({ queryKey: ['spec-skipped'], queryFn: fetchSkippedSpecs, enabled: open })
  const reopen = useMutation({ mutationFn: (lookupId: string) => reopenSpecDisc(lookupId), onSuccess: () => refreshSpecs(queryClient) })
  if (count === 0) return null
  return (
    <section className="space-y-3" aria-labelledby="specs-skipped-heading">
      <h2 id="specs-skipped-heading" className="section-heading">
        <button
          type="button"
          className="inline-flex min-h-11 items-center gap-2 text-left"
          aria-expanded={open}
          aria-controls="specs-skipped-list"
          onClick={() => setOpen((value) => !value)}
        >
          No UK page ({COUNT.format(count)})
          <ChevronDown className={cn('h-4 w-4 text-muted-foreground transition-transform', open && 'rotate-180')} aria-hidden />
        </button>
      </h2>
      {open ? (
        <div id="specs-skipped-list" className="space-y-2">
          <p className="text-xs text-muted-foreground">Put one back if you find its UK page: it returns to its shelf for a link.</p>
          {skipped.isPending ? <StatePanel compact tone="loading" title="Loading the discs with no UK page" /> : null}
          {skipped.isError ? (
            <StatePanel compact tone="error" title="The list is unavailable" description={queryErrorMessage(skipped.error, 'Could not load the list.')} />
          ) : null}
          {skipped.data ? (
            <ul className="archive-panel divide-y divide-border">
              {skipped.data.items.map((disc) => (
                <li key={disc.lookupId} className="flex items-center justify-between gap-3 px-4 py-2.5">
                  <div className="min-w-0">
                    <Link to={`/movies/${disc.movieId}`} className="text-sm font-semibold text-foreground hover:text-primary">
                      {disc.filmTitle}
                    </Link>
                    <p className="text-xs text-muted-foreground">
                      {[disc.year ? String(disc.year) : 'No year', FORMAT_NAMES[disc.formatCode] ?? disc.formatCode, disc.placeLabel].join(' · ')}
                    </p>
                  </div>
                  <Button
                    type="button"
                    size="sm"
                    variant="ghost"
                    className="shrink-0"
                    disabled={reopen.isPending}
                    aria-label={`Look again at ${disc.filmTitle}`}
                    onClick={() => reopen.mutate(disc.lookupId)}
                  >
                    <RotateCcw aria-hidden /> Look again
                  </Button>
                </li>
              ))}
            </ul>
          ) : null}
          {skipped.data && skipped.data.total > skipped.data.items.length ? (
            <p className="text-xs text-muted-foreground">
              Showing {skipped.data.items.length} of {COUNT.format(skipped.data.total)}.
            </p>
          ) : null}
          {reopen.isError ? (
            <p role="alert" className="text-sm text-destructive-text">
              {queryErrorMessage(reopen.error, 'That disc could not be put back.')}
            </p>
          ) : null}
        </div>
      ) : null}
    </section>
  )
}

/**
 * The queue shelf by shelf (AI2, #406): every shelf with a disc waiting, in the collection's
 * order, with its count; one shelf open at a time, its discs by title.
 */
function ShelfQueue() {
  const [place, setPlace] = useState<string | null>(null)
  const [shut, setShut] = useState(false)
  const queueQuery = useQuery({
    queryKey: ['spec-queue', place],
    queryFn: () => fetchSpecQueue(place),
    placeholderData: (previous) => previous,
  })
  const data = queueQuery.data
  const queueState = listState(queueQuery, (data?.shelves.length ?? 0) === 0)
  return (
    <section className="space-y-3" aria-labelledby="specs-queue-heading">
      <h2 id="specs-queue-heading" className="section-heading">
        Need you{data ? ` (${COUNT.format(data.total)})` : ''}
      </h2>
      {data && data.total > 0 ? (
        <p className="text-xs text-muted-foreground">Shelf by shelf. Open one, take what you can see, and move along.</p>
      ) : null}
      {queueState === 'loading' ? <StatePanel compact tone="loading" title="Loading the discs waiting for you" /> : null}
      {queueState === 'error' ? (
        <StatePanel compact tone="error" title="The queue is unavailable" description={queryErrorMessage(queueQuery.error, 'Could not load the queue.')} />
      ) : null}
      {queueState === 'empty' ? <p className="text-sm text-muted-foreground">Nothing is waiting for you.</p> : null}
      {data?.shelves.map((shelf) => {
        const open = !shut && data.place === shelf.place
        const loading = queueQuery.isFetching && place === shelf.place && data.place !== shelf.place
        const id = `shelf-${shelf.place.replace(/[^A-Za-z0-9]+/g, '-')}`
        return (
          <div key={shelf.place} className="space-y-3">
            <h3 className="m-0">
              <button
                type="button"
                className="flex min-h-11 w-full items-center justify-between gap-3 rounded-md border border-border bg-card px-3 text-left text-sm font-semibold text-foreground hover:bg-muted/40"
                aria-expanded={open}
                aria-controls={id}
                aria-label={`${shelf.label}: ${COUNT.format(shelf.discs)} ${shelf.discs === 1 ? 'disc' : 'discs'}`}
                onClick={() => {
                  if (data.place === shelf.place) setShut((value) => !value)
                  else {
                    setPlace(shelf.place)
                    setShut(false)
                  }
                }}
              >
                <span>{shelf.label}</span>
                <span className="flex items-center gap-2 text-muted-foreground">
                  {loading ? <Loader2 className="h-4 w-4 animate-spin" aria-hidden /> : null}
                  <span className="tabular-nums">{COUNT.format(shelf.discs)}</span>
                  <ChevronDown className={cn('h-4 w-4 transition-transform', open && 'rotate-180')} aria-hidden />
                </span>
              </button>
            </h3>
            {open ? (
              <div id={id} className="space-y-3">
                <ShelfTap key={shelf.place} items={data.items} label={shelf.label} />
                {data.items.map((item) => <QueueCard key={item.lookupId} item={item} />)}
              </div>
            ) : null}
          </div>
        )
      })}
    </section>
  )
}

/**
 * Disc specs — Batch T7, `DECISIONS.md` #202 within #110.
 *
 * **Where Craig settles the discs the matcher would not.** A search proposes Blu-ray.com
 * pages; one clear UK match is accepted on its own, and every other disc lands here with its
 * candidates and the reason. Choosing a page fetches nothing: the next batch does, at the
 * pace #110 sets, and a 403 or 429 from the site halts everything.
 */
export default function SpecsPage() {
  const queryClient = useQueryClient()
  const backfillQuery = useQuery({
    queryKey: ['spec-backfill'],
    queryFn: fetchSpecBackfill,
    refetchInterval: (current) => (current.state.data?.run?.status === 'running' ? 10_000 : false),
  })
  const batch = useMutation({
    mutationFn: startSpecBatch,
    onSuccess: () => void queryClient.invalidateQueries({ queryKey: ['spec-backfill'] }),
  })

  const backfill = backfillQuery.data
  const running = backfill?.run?.status === 'running'
  const notStarted = batch.data && batch.data.outcome !== 'started' ? NOT_STARTED[batch.data.outcome] : null

  return (
    <div className="page-shell-narrow space-y-6">
      <PageHeader
        eyebrow="Craig’s tools"
        title="Disc specs"
        description="Finding each Blu-ray and 4K disc's Blu-ray.com page, then reading its video, audio and region."
      />

      {backfill?.halted ? (
        <div role="alert" className="flex gap-2 rounded-md border border-destructive/30 bg-destructive/10 p-3 text-sm text-destructive-text">
          <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" aria-hidden />
          <p>
            The Blu-ray.com integration is halted{backfill.haltedReason ? `: ${backfill.haltedReason}` : ''}. Nothing is fetched
            until you decide to resume it (DECISIONS.md #110).
          </p>
        </div>
      ) : null}
      {backfill && !backfill.searchConfigured ? (
        <p className="rounded-md border border-border bg-muted/40 p-3 text-sm leading-6 text-muted-foreground">
          Searching isn&rsquo;t set up yet: the Brave key is missing. Until it&rsquo;s added, only pages you choose
          are fetched.
        </p>
      ) : null}

      {backfillQuery.isError ? (
        <StatePanel compact tone="error" title="Coverage is unavailable" description={queryErrorMessage(backfillQuery.error, 'Could not load the backfill.')} />
      ) : null}
      {backfill ? <Coverage backfill={backfill} /> : null}

      {backfill && !backfill.halted ? (
        <div className="space-y-2">
          <Button type="button" variant="secondary" disabled={batch.isPending || running} onClick={() => batch.mutate()}>
            {batch.isPending || running ? <Loader2 className="animate-spin" aria-hidden /> : <Play aria-hidden />}
            {running ? 'A batch is running' : 'Run a batch now'}
          </Button>
          {notStarted ? <p className="text-xs text-muted-foreground">{notStarted}</p> : null}
          {batch.isError ? (
            <p role="alert" className="text-sm text-destructive-text">
              {queryErrorMessage(batch.error, 'The batch could not be started.')}
            </p>
          ) : null}
        </div>
      ) : null}

      <ShelfQueue />
      {backfill ? <NoUkPageList count={backfill.coverage.skipped} /> : null}
    </div>
  )
}
