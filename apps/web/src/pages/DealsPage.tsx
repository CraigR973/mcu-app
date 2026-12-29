import { useEffect, useRef, useState } from 'react'
import { CancelledError, useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { ExternalLink, Loader2, Tag, X } from 'lucide-react'
import { Link, useSearchParams } from 'react-router'

import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { PageHeader } from '@/components/ui/page-header'
import { StatePanel } from '@/components/ui/state-panel'
import { FormatBadge } from '@/components/movies/FormatBadge'
import { Poster } from '@/components/movies/Poster'
import { useAuth } from '@/context/auth'
import {
  DEALS_STEP,
  dismissDeal,
  fetchDeals,
  FORMATS,
  type Deal,
  type DealFilters,
  type DealList,
} from '@/lib/api'
import { NOTHING_WANTED } from '@/lib/nothing-wanted'
import { listState, queryErrorMessage } from '@/lib/query-state'
import { cn, formatDate, formatDayMonth } from '@/lib/utils'

/** §5.10's discount filter, as thresholds rather than a slider — the question is
 *  "anything worth looking at?", not "exactly 37%". */
const DISCOUNT_STEPS = [10, 25, 50] as const
/** Batch T8a's finds, named so by the API (`services/ebay_watch/scan.py`). */
const EBAY = 'eBay'

/**
 * The filters and how far the list was opened live in the address, so Back from a film's page
 * finds the same deals (#469); until then both were forgotten with the page. Whatever the address
 * holds that is not one of the page's own choices is left out.
 */
function readAddress(params: URLSearchParams): { filters: DealFilters; shown: number } {
  const retailer = params.get('shop')
  const genre = params.get('genre')
  const formatCode = FORMATS.find((format) => format.value === params.get('format'))?.value
  const minDiscount = DISCOUNT_STEPS.find((step) => String(step) === params.get('off'))
  const shown = Number(params.get('shown'))
  return {
    filters: {
      ...(retailer ? { retailer } : {}),
      ...(genre ? { genre } : {}),
      ...(formatCode ? { formatCode } : {}),
      ...(minDiscount ? { minDiscount } : {}),
    },
    shown: shown > DEALS_STEP && shown % DEALS_STEP === 0 ? shown : DEALS_STEP,
  }
}

function writeAddress(filters: DealFilters, shown: number): URLSearchParams {
  const params = new URLSearchParams()
  if (filters.retailer) params.set('shop', filters.retailer)
  if (filters.genre) params.set('genre', filters.genre)
  if (filters.formatCode) params.set('format', filters.formatCode)
  if (filters.minDiscount) params.set('off', String(filters.minDiscount))
  if (shown > DEALS_STEP) params.set('shown', String(shown))
  return params
}

function dealsQueryOptions(filters: DealFilters, shown: number) {
  return {
    queryKey: ['deals', shown > DEALS_STEP ? { ...filters, limit: shown } : filters],
    queryFn: () => fetchDeals(filters, shown),
  }
}

/** The figure an eBay find was judged against, with its source. */
function usualSourcesLine(sources: NonNullable<Deal['usualSources']>): string {
  return sources
    .map(({ source, price }) => `${source}: £${price}${source === EBAY ? ' before postage' : ''}`)
    .join(' · ')
}

/**
 * Batch X2 (UX48-02): when each source last answered, for the empty page. Before X2 it said
 * "The sale pages have not been scraped yet" while the eBay scan, the main source, was blind.
 */
function sourcesLine(sources: DealList['sources']): string {
  if (sources.length === 0) return 'No source has answered yet.'
  return (
    sources
      .map(({ name, lastAnsweredAt }) => {
        const verb = name === EBAY ? 'was last read' : "'s sale page last gave a deal"
        const subject = name === EBAY ? 'eBay' : name
        const glue = name === EBAY ? ' ' : ''
        return lastAnsweredAt
          ? `${subject}${glue}${verb} ${formatDayMonth(lastAnsweredAt)}`
          : `${subject} has not answered yet`
      })
      .join('; ') + '.'
  )
}

/**
 * AS3 (MK61-01): the film's poster, else the shop's own picture of the disc, else the
 * placeholder. Every shop deal stores its picture, but the card drew only a matched film's
 * poster, so 264 of 287 live sale cards were grey tiles. The shop's picture is the edition
 * itself (the box, the slipcase), so it is shown whole rather than cropped to a poster. Loaded
 * lazily, with no referrer sent to the shop's image host, and the placeholder if it fails.
 * eBay finds keep the film's poster: each is a film the scan was looking for.
 */
function DealPicture({ deal, isEbay }: { deal: Deal; isEbay: boolean }) {
  const [failed, setFailed] = useState(false)
  if (deal.posterPath || isEbay || !deal.imageUrl || failed) {
    return <Poster path={failed ? null : deal.posterPath} title={deal.title} className="w-full" />
  }
  return (
    <img
      src={deal.imageUrl}
      alt={`${deal.title} picture`}
      loading="lazy"
      decoding="async"
      referrerPolicy="no-referrer"
      className="aspect-[2/3] w-full bg-muted object-contain"
      onError={() => setFailed(true)}
    />
  )
}

/**
 * AS4 (MK61-02, #452): what a shop deal's price can honestly be set beside. Only a higher price
 * the app itself saw there in the last 28 days is struck through and earns a percentage; a
 * recommended retail price is called one, and any other earlier price is the shop's own word.
 * An API a deploy behind sends the shop's "was" with no date, so it shows neither.
 */
function shopPrice(deal: Deal) {
  const seen = deal.wasPrice && deal.seenHigherOn ? deal.wasPrice : null
  const beside = deal.rrp
    ? `RRP £${deal.rrp}`
    : !seen && deal.shopSaysWas
      ? `the shop says was £${deal.shopSaysWas}`
      : null
  const notes = [
    seen && deal.seenHigherOn ? `The app saw it here at £${seen} on ${formatDate(deal.seenHigherOn)}.` : null,
    deal.samePriceSince ? `At this price since ${formatDate(deal.samePriceSince)}.` : null,
    deal.multibuy
      ? `Multibuy: ${deal.multibuy}${deal.multibuyEach ? `, £${deal.multibuyEach} each` : ''}.`
      : null,
  ].filter((note) => note !== null)
  return { seen, beside, notes }
}

function DealCard({ deal }: { deal: Deal }) {
  const queryClient = useQueryClient()
  const { profile } = useAuth()
  const canEdit = profile?.role === 'admin'

  const dismiss = useMutation({
    mutationFn: () => dismissDeal(deal.id, true),
    // A list read before this deal went would bring it back, so any still on its way is dropped
    // and every list is read again. Awaited, so the button stays busy until the card has gone.
    onSuccess: async () => {
      await queryClient.cancelQueries({ queryKey: ['deals'] })
      await queryClient.invalidateQueries({ queryKey: ['deals'] })
    },
  })

  const isEbay = deal.retailer === EBAY
  const shop = isEbay ? null : shopPrice(deal)
  const backed = deal.discountBacked && (isEbay || Boolean(shop?.seen))

  return (
    // `min-w-0`: a grid item is otherwise as wide as its longest unbroken line, and an eBay
    // title is 80 characters (Batch T8a). The truncated title then ran off the card.
    // `tabIndex`: "Show more" moves the focus to the first card it adds.
    <article tabIndex={-1} className="archive-panel flex min-w-0 gap-3 p-3 sm:p-4">
      <div className="w-16 shrink-0 sm:w-20">
        <DealPicture deal={deal} isEbay={isEbay} />
      </div>

      <div className="flex min-w-0 flex-1 flex-col gap-2">
        <div className="flex items-start justify-between gap-2">
          <div className="min-w-0">
            {/* Batch X1: an eBay find's title is the listing's own, and it is the one tell
                for a wrong product no rule can see ("… James Cameron"), so it wraps to three
                lines. AS3 (UX62-01): a shop's title wraps to two, not one: cut to a line,
                "Harbour Lights (1961) …" lost exactly the words naming the edition. */}
            <h3
              className={cn(
                'break-words font-display text-base font-semibold text-foreground',
                isEbay ? 'line-clamp-3' : 'line-clamp-2',
              )}
            >
              {deal.movieId ? (
                <Link to={`/movies/${deal.movieId}`} className="hover:underline">
                  {deal.title}
                </Link>
              ) : (
                deal.title
              )}
            </h3>
            {/* Batch X1: what is for sale, in the listing's own words, and when its price
                was last seen (eBay's licence asks for the age when it is not live). */}
            <p className="mt-0.5 text-xs text-muted-foreground">
              {[deal.retailer, deal.condition, `Seen ${formatDayMonth(deal.lastSeenAt)}`]
                .filter(Boolean)
                .join(' · ')}
            </p>
          </div>
          {/* A percentage only on a figure of 5+ asks or 3+ sales (AG6, MK53-04), or against a
              higher price the app saw at the shop (AS4, MK61-02). */}
          {deal.discountPercent && backed ? (
            <Badge tone="success">−{deal.discountPercent}%</Badge>
          ) : null}
          {deal.discountPercent && isEbay && !backed ? (
            <Badge tone="neutral">Under the few asks seen</Badge>
          ) : null}
        </div>

        <div className="flex flex-wrap items-baseline gap-2">
          <span className="font-display text-xl font-semibold text-foreground">
            £{deal.price}
          </span>
          {/* An eBay find includes postage and is judged against the disc's used figure.
              The line beneath names the figure's source. */}
          {deal.wasPrice && isEbay ? (
            <span className="text-sm text-muted-foreground">
              with postage · judged against £{deal.wasPrice}
            </span>
          ) : null}
          {shop?.seen ? (
            <s className="text-sm text-muted-foreground">£{shop.seen}</s>
          ) : null}
          {deal.formatCode ? <FormatBadge format={deal.formatCode} /> : null}
          {/* After the format, so that on a phone the longer one takes a line of its own rather
              than leaving the format alone on one. */}
          {shop?.beside ? (
            <span className="text-sm text-muted-foreground">{shop.beside}</span>
          ) : null}
        </div>

        {isEbay && deal.usualSources ? (
          <p className="break-words text-xs text-muted-foreground">{usualSourcesLine(deal.usualSources)}</p>
        ) : null}

        {shop?.notes.map((note) => (
          <p key={note} className="text-xs text-muted-foreground">{note}</p>
        ))}

        {/* An unmatched deal is shown rather than hidden — it is the evidence the matcher
            needs work, and hiding it would make a broken matcher look like a quiet sale. */}
        {!deal.movieId && (
          <p className="text-xs text-muted-foreground">Not matched to a film in the archive.</p>
        )}

        <div className="mt-auto flex flex-wrap gap-2 pt-1">
          <Button asChild size="sm" variant="secondary">
            <a href={deal.url} target="_blank" rel="noopener noreferrer">
              View at {deal.retailer} <ExternalLink aria-hidden />
            </a>
          </Button>
          {/* eBay's sold-search page offers a person a separate comparison in their browser. */}
          {isEbay && deal.soldListingsUrl ? (
            <Button asChild size="sm" variant="ghost">
              <a href={deal.soldListingsUrl} target="_blank" rel="noopener noreferrer">
                Sold on eBay <ExternalLink aria-hidden />
              </a>
            </Button>
          ) : null}
          {canEdit && (
            <Button
              type="button"
              size="sm"
              variant="ghost"
              onClick={() => dismiss.mutate()}
              disabled={dismiss.isPending}
            >
              {dismiss.isPending ? <Loader2 className="animate-spin" aria-hidden /> : <X aria-hidden />}
              Not interested
            </Button>
          )}
        </div>

        {dismiss.isError && (
          <p role="alert" className="text-sm text-destructive-text">
            {queryErrorMessage(dismiss.error, 'Could not dismiss this deal.')}
          </p>
        )}
      </div>
    </article>
  )
}

/**
 * The next 60 (#469). They are fetched before the page opens to them, so a request that fails
 * leaves every deal on show where it was. The caller gives it a key of the filters: one changed
 * while the next 60 are on their way starts a new button, and the old answer opens nothing.
 */
function ShowMore({
  filters,
  shown,
  onShown,
}: {
  filters: DealFilters
  shown: number
  onShown: (shown: number) => void
}) {
  const queryClient = useQueryClient()
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<unknown>(null)
  const here = useRef(false)
  useEffect(() => {
    here.current = true
    return () => {
      here.current = false
    }
  }, [])

  /** Read again when a dismissal dropped the list on its way (see the card's own mutation). */
  async function load(next: number): Promise<void> {
    try {
      await queryClient.fetchQuery(dealsQueryOptions(filters, next))
    } catch (reason) {
      if (!(reason instanceof CancelledError)) throw reason
      await load(next)
    }
  }

  async function showMore() {
    const next = shown + DEALS_STEP
    setLoading(true)
    setError(null)
    try {
      await load(next)
      // The reader may have opened a film meanwhile: its address is not this page's to change.
      if (here.current) onShown(next)
    } catch (reason) {
      if (here.current) setError(reason)
    } finally {
      if (here.current) setLoading(false)
    }
  }

  return (
    <div className="flex flex-col items-center gap-2">
      <Button type="button" variant="outline" disabled={loading} onClick={() => void showMore()}>
        {loading ? <Loader2 className="animate-spin" aria-hidden /> : null}
        Show more
      </Button>
      {error ? (
        <p role="alert" className="text-sm text-destructive-text">
          {queryErrorMessage(error, 'Could not load more deals.')}
        </p>
      ) : null}
    </div>
  )
}

/**
 * §5.9's feed and §5.10's curation.
 *
 * **The feed is empty until somebody runs a scrape, and that is the honest state.**
 * §5.9's acceptance requires a live run against real retailer sale pages, which
 * `docs/agent-commands/group-start.md` puts in the owner's hands — so the empty state
 * says who has to do what rather than implying there is simply nothing on offer.
 */
export default function DealsPage() {
  const [params, setParams] = useSearchParams()
  const { filters, shown } = readAddress(params)
  const { profile } = useAuth()
  const canEdit = profile?.role === 'admin'

  const dealsQuery = useQuery(dealsQueryOptions(filters, shown))

  const data = dealsQuery.data
  const items = data?.items ?? []
  const total = data?.total ?? items.length
  const state = listState(dealsQuery, items.length === 0)
  const filtered = Object.values(filters).some(Boolean)

  /** A changed filter starts again at the first 60. */
  function choose(change: DealFilters) {
    setParams(writeAddress({ ...filters, ...change }, DEALS_STEP), { replace: true })
  }

  const clear = () => setParams(new URLSearchParams(), { replace: true })

  // The button moves below the cards it adds, so the focus goes to the first of them: a keyboard
  // or a screen reader would otherwise be left past all 60. The page itself does not move.
  const cards = useRef<HTMLDivElement>(null)
  const firstNew = useRef<number | null>(null)
  useEffect(() => {
    if (firstNew.current === null) return
    const card = cards.current?.children[firstNew.current]
    firstNew.current = null
    if (card instanceof HTMLElement) card.focus({ preventScroll: true })
  }, [items.length])

  return (
    <div className="page-shell space-y-6">
      <PageHeader
        eyebrow="On offer"
        title="Deals"
        description="Discounted discs from the shops the archive watches. Anything you already own on the same format or better is filtered out. A percentage is only ever against prices the app has seen itself."
      />

      {data?.wantedEmpty ? <p className="text-sm text-muted-foreground">{NOTHING_WANTED}</p> : null}

      {/* §5.10's four filters: retailer, genre, format, discount. Only values actually
          present in the feed are offered, so no filter can produce a guaranteed blank. */}
      {items.length > 0 || filtered ? (
        <section className="archive-panel space-y-3 p-4" aria-label="Filter the deals">
          <div className="flex flex-wrap gap-2">
            {DISCOUNT_STEPS.map((step) => (
              <Button
                key={step}
                type="button"
                size="sm"
                variant={filters.minDiscount === step ? 'default' : 'outline'}
                onClick={() => choose({ minDiscount: filters.minDiscount === step ? null : step })}
              >
                {step}% or more
              </Button>
            ))}
            {FORMATS.filter((format) => format.value !== 'download').map((format) => (
              <Button
                key={format.value}
                type="button"
                size="sm"
                variant={filters.formatCode === format.value ? 'default' : 'outline'}
                onClick={() =>
                  choose({ formatCode: filters.formatCode === format.value ? null : format.value })
                }
              >
                {format.label}
              </Button>
            ))}
          </div>

          {(data?.retailers.length ?? 0) > 0 && (
            <div className="flex flex-wrap gap-2 border-t border-border pt-3">
              {data?.retailers.map((retailer) => (
                <Button
                  key={retailer}
                  type="button"
                  size="sm"
                  variant={filters.retailer === retailer ? 'default' : 'outline'}
                  onClick={() => choose({ retailer: filters.retailer === retailer ? null : retailer })}
                >
                  {retailer}
                </Button>
              ))}
            </div>
          )}

          {(data?.genres.length ?? 0) > 0 && (
            <div className="flex flex-wrap gap-2 border-t border-border pt-3">
              {data?.genres.map((genre) => (
                <Button
                  key={genre}
                  type="button"
                  size="sm"
                  variant={filters.genre === genre ? 'default' : 'outline'}
                  onClick={() => choose({ genre: filters.genre === genre ? null : genre })}
                >
                  {genre}
                </Button>
              ))}
            </div>
          )}

          {filtered && (
            <Button type="button" size="sm" variant="ghost" onClick={clear}>
              Clear filters
            </Button>
          )}
        </section>
      ) : null}

      {state === 'loading' ? (
        <StatePanel tone="loading" title="Loading deals" description="Checking what is on offer…" />
      ) : state === 'offline' ? (
        <StatePanel
          tone="offline"
          title="Deals are not cached"
          description="They change too often to be useful offline."
          action={
            <Button type="button" variant="outline" onClick={() => void dealsQuery.refetch()}>
              Try again
            </Button>
          }
        />
      ) : state === 'error' ? (
        <StatePanel
          tone="error"
          title="Could not load the deals"
          description={queryErrorMessage(dealsQuery.error, 'The feed did not respond.')}
          action={
            <Button type="button" variant="outline" onClick={() => void dealsQuery.refetch()}>
              Try again
            </Button>
          }
        />
      ) : state === 'empty' ? (
        <StatePanel
          tone="empty"
          icon={Tag}
          title={filtered ? 'Nothing matches those filters' : 'Nothing on offer right now'}
          description={
            filtered
              ? 'Try widening the discount or clearing a filter.'
              : `${sourcesLine(data?.sources ?? [])}${
                  canEdit ? ' A shop\'s sale page is checked from Retailers.' : ''
                }`
          }
          action={
            filtered ? (
              <Button type="button" variant="outline" onClick={clear}>
                Clear filters
              </Button>
            ) : canEdit ? (
              <Button asChild variant="outline">
                <Link to="/retailers">Go to Retailers</Link>
              </Button>
            ) : undefined
          }
        />
      ) : (
        <>
          <p className="text-sm text-muted-foreground">
            {/* AS4: until then this said "60 deals" when the first 60 of 279 were on show. */}
            {items.length < total ? `${items.length} of ${total}` : items.length}{' '}
            {total === 1 ? 'deal' : 'deals'}
            {filtered ? ' matching your filters' : ''}.
          </p>
          <div ref={cards} className={cn('grid gap-4', 'sm:grid-cols-2 xl:grid-cols-3')}>
            {items.map((deal) => (
              <DealCard key={deal.id} deal={deal} />
            ))}
          </div>
          {items.length < total ? (
            <ShowMore
              key={writeAddress(filters, DEALS_STEP).toString()}
              filters={filters}
              shown={shown}
              onShown={(next) => {
                firstNew.current = items.length
                setParams(writeAddress(filters, next), { replace: true })
              }}
            />
          ) : null}
        </>
      )}
    </div>
  )
}
