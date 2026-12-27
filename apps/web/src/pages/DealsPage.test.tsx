import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { renderToStaticMarkup } from 'react-dom/server'
import { MemoryRouter } from 'react-router'
import { describe, expect, it, vi } from 'vitest'

import type { Deal } from '@/lib/api'

vi.mock('@/context/auth', () => ({
  useAuth: () => ({ profile: { id: 'p1', displayName: 'Craig', role: 'admin' } }),
}))

const { default: DealsPage } = await import('./DealsPage')

function markup(node: React.ReactElement, deals: Deal[] = [], extra: { wantedEmpty?: boolean; total?: number } = {}) {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } })
  // Seed the cache so the page renders its loaded state without a network round trip —
  // the same approach the other page tests take.
  client.setQueryData(['deals', {}], {
    items: deals,
    total: deals.length,
    retailers: [...new Set(deals.map((deal) => deal.retailer))],
    genres: [...new Set(deals.flatMap((deal) => deal.genres))],
    ...extra,
  })
  return renderToStaticMarkup(
    <QueryClientProvider client={client}>
      <MemoryRouter>{node}</MemoryRouter>
    </QueryClientProvider>,
  )
}

const deal: Deal = {
  id: '3f2504e0-4f89-11d3-9a0c-0305e82c3303',
  retailer: 'Zavvi',
  title: 'Cross Of Iron',
  url: 'https://www.zavvi.com/p/blu-ray/cross-of-iron/10369739/',
  imageUrl: null,
  formatCode: 'blu_ray',
  price: '12.99',
  wasPrice: '24.99',
  currency: 'GBP',
  discountPercent: 48,
  discountBacked: true,
  // AS4 (#452): the app saw it at £24.99 there itself, which is what earns the badge.
  seenHigherOn: '2026-09-10',
  rrp: null,
  shopSaysWas: null,
  samePriceSince: null,
  multibuy: null,
  multibuyEach: null,
  movieId: '3f2504e0-4f89-11d3-9a0c-0305e82c3304',
  tmdbId: 11234,
  posterPath: '/cross.jpg',
  genres: ['War'],
  firstSeenAt: '2026-09-12T09:00:00Z',
  lastSeenAt: '2026-09-12T09:00:00Z',
  usualSources: null,
  soldListingsUrl: null,
  condition: null,
  usualListings: null,
}

/** An eBay find judged against the postage-inclusive used figure. */
const ebayFind: Deal = {
  ...deal,
  id: '3f2504e0-4f89-11d3-9a0c-0305e82c3305',
  retailer: 'eBay',
  title: 'Star Wars The Last Jedi 4K UHD + Blu-ray',
  url: 'https://www.ebay.co.uk/itm/298708357566',
  formatCode: '4k_uhd',
  price: '4.75',
  wasPrice: '12.00',
  discountPercent: 60,
  seenHigherOn: null,
  lastSeenAt: '2026-09-30T19:14:57Z',
  condition: 'Very good',
  usualListings: 12,
  usualSources: [{ source: 'Lower quartile of used asks, postage in', price: '12.00' }],
  soldListingsUrl:
    'https://www.ebay.co.uk/sch/i.html?_nkw=Star+Wars%3A+The+Last+Jedi+4K&_sacat=617&LH_Sold=1&LH_Complete=1',
}

describe('DealsPage', () => {
  it('shows the discount, both prices and where to buy it', () => {
    const html = markup(<DealsPage />, [deal])

    expect(html).toContain('−48%')
    expect(html).toContain('£12.99')
    expect(html).toContain('£24.99')
    expect(html).toContain('View at Zavvi')
    expect(html).toContain('https://www.zavvi.com/p/blu-ray/cross-of-iron/10369739/')
  })

  it('opens the retailer in a new tab without handing it a window reference', () => {
    // `noopener` is not optional on a `_blank` link to somebody else's site.
    const html = markup(<DealsPage />, [deal])

    expect(html).toContain('rel="noopener noreferrer"')
  })

  it('offers §5.10’s four filters, and only values the feed actually has', () => {
    const html = markup(<DealsPage />, [deal])

    expect(html).toContain('25% or more') // discount
    expect(html).toContain('Blu-ray') // format
    expect(html).toContain('Zavvi') // retailer
    expect(html).toContain('War') // genre
    // A genre nothing in the feed carries is not offered, so no filter can produce a
    // guaranteed blank.
    expect(html).not.toContain('Western')
  })

  it('says an unmatched deal is unmatched rather than hiding it', () => {
    // A deal the matcher could not place is the evidence that the matcher needs work.
    // Hiding it would make a broken matcher look like a quiet sale page.
    const html = markup(<DealsPage />, [{ ...deal, movieId: null, posterPath: null }])

    expect(html).toContain('Not matched to a film in the archive')
    expect(html).toContain('Cross Of Iron')
  })

  it('puts a percentage only on a figure of five or more asks — AG6', () => {
    const thin = markup(<DealsPage />, [
      {
        ...ebayFind,
        discountBacked: false,
        usualListings: 3,
        usualSources: [{ source: 'Lower quartile of used asks, postage in', price: '12.00' }],
      },
    ])
    expect(thin).not.toContain('−60%')
    expect(thin).toContain('Under the few asks seen')
    expect(thin).toContain('with postage · judged against £12.00')

    const firm = markup(<DealsPage />, [ebayFind])
    expect(firm).toContain('−60%')
    expect(firm).not.toContain('Under the few asks seen')
  })

  // AS4 (MK61-02, #452): every shop "was" got a struck price, a green badge and the sort, though
  // Arrow's is its RRP and Second Sight's a price unchanged for three months.
  /** Arrow's cards as they stood on 27 Dec: £18 against an RRP of £24.99, in "3 for £45". */
  const arrow: Deal = {
    ...deal,
    id: '3f2504e0-4f89-11d3-9a0c-0305e82c3307',
    retailer: 'Arrow Video',
    title: 'The Game Trilogy Blu-ray',
    url: 'https://www.arrowfilms.com/p/blu-ray/the-game-trilogy-blu-ray/15844400/',
    price: '18.00',
    wasPrice: null,
    discountPercent: null,
    discountBacked: false,
    seenHigherOn: null,
    rrp: '24.99',
    multibuy: '3 for £45',
    multibuyEach: '15.00',
  }
  /** The struck price and the percentage: what no unbacked shop price may have. */
  const claimsASaving = (html: string) => /<s[ >]|line-through|−\d+%/.test(html)

  it('calls an RRP an RRP, with no strike and no badge, and names the multibuy — AS4', () => {
    const html = markup(<DealsPage />, [arrow])

    expect(html).toContain('RRP £24.99')
    expect(html).toContain('Multibuy: 3 for £45, £15.00 each.')
    expect(html).not.toContain('the shop says')
    expect(claimsASaving(html)).toBe(false)
  })

  it('gives a multibuy no price each when it is no cheaper, and none when none is named — AS4', () => {
    expect(markup(<DealsPage />, [{ ...arrow, multibuyEach: null }])).toContain('Multibuy: 3 for £45.')
    expect(markup(<DealsPage />, [{ ...arrow, multibuy: null, multibuyEach: null }])).not.toContain('Multibuy')
  })

  it('says a shop\'s own "was" is the shop\'s word until the app has seen it — AS4', () => {
    const html = markup(<DealsPage />, [{ ...arrow, retailer: '101 Films', rrp: null, multibuy: null, shopSaysWas: '22.00' }])

    expect(html).toContain('the shop says was £22.00')
    expect(html).not.toContain('RRP')
    expect(claimsASaving(html)).toBe(false)
  })

  it('strikes and badges the higher price the app saw, not the one the shop claims — AS4', () => {
    const html = markup(<DealsPage />, [
      { ...arrow, retailer: '101 Films', rrp: null, multibuy: null, shopSaysWas: '25.00', wasPrice: '22.00', discountPercent: 18, discountBacked: true, seenHigherOn: '2026-09-10' },
    ])

    expect(html).toContain('−18%')
    expect(html).toMatch(/<s [^>]*>£22\.00<\/s>/)
    expect(html).toMatch(/The app saw it here at £22\.00 on 10 Sep/)
    expect(html).not.toContain('25.00')
  })

  it('says how long a price has stood, beside the shop\'s word for it — AS4', () => {
    const html = markup(<DealsPage />, [
      { ...arrow, retailer: 'Second Sight', rrp: null, multibuy: null, shopSaysWas: '24.99', samePriceSince: '2025-11-28' },
    ])

    expect(html).toContain('At this price since 28 Nov 2025.')
    expect(html).toContain('the shop says was £24.99')
    expect(claimsASaving(html)).toBe(false)
  })

  it('claims nothing from an API before AS4, which sent the shop\'s "was" as if seen', () => {
    const html = markup(<DealsPage />, [{ ...arrow, rrp: null, multibuy: null, wasPrice: '24.99', discountPercent: 28, discountBacked: true }])

    expect(html).toContain('£18.00')
    expect(claimsASaving(html)).toBe(false)
    expect(html).not.toContain('24.99')
    expect(html).not.toContain('Under the few asks seen')
  })

  it('says how many deals there are when it shows only the first of them — AS4', () => {
    expect(markup(<DealsPage />, [arrow], { total: 279 })).toContain('1 of 279 deals.')
    expect(markup(<DealsPage />, [arrow])).toContain('1 deal.')
  })

  it('says what an eBay find was judged against, and links to sold listings', () => {
    const html = markup(<DealsPage />, [ebayFind])

    expect(html).toContain('with postage · judged against £12.00')
    expect(html).toContain('Lower quartile of used asks, postage in: £12.00')
    expect(html).toContain('Sold on eBay')
    // React escapes the ampersands in an attribute.
    expect(html).toContain(ebayFind.soldListingsUrl?.replaceAll('&', '&amp;'))
  })

  it('names the listing\'s condition and when every deal\'s price was last seen', () => {
    // Batch X1: "Seen 30 Sep" on every card, a shop's and an eBay find's alike.
    const html = markup(<DealsPage />, [ebayFind, deal])

    expect(html).toContain('eBay · Very good · Seen 30 Sep')
    expect(html).toContain('Zavvi · Seen 12 Sep')
    expect(html).toContain('Star Wars The Last Jedi 4K UHD + Blu-ray')
  })

  it('gives a shop\'s own deal no sold-listings link and no parts', () => {
    const html = markup(<DealsPage />, [deal])

    expect(html).not.toContain('Sold on eBay')
    expect(html).not.toContain('before postage')
  })

  it('says when each source last answered when nothing is on offer — Batch X2', () => {
    // Before X2 it said the sale pages had not been scraped, while the eBay scan, the main
    // source since T8a, was blind; and Deals left the menu.
    const client = new QueryClient({ defaultOptions: { queries: { retry: false } } })
    client.setQueryData(['deals', {}], {
      items: [],
      total: 0,
      retailers: [],
      genres: [],
      sources: [
        { name: 'eBay', lastAnsweredAt: '2026-10-12T20:23:00Z' },
        { name: 'Zavvi', lastAnsweredAt: '2026-09-30T19:14:00Z' },
      ],
    })
    const html = renderToStaticMarkup(
      <QueryClientProvider client={client}>
        <MemoryRouter>
          <DealsPage />
        </MemoryRouter>
      </QueryClientProvider>,
    )

    expect(html).toContain('Nothing on offer right now')
    expect(html).toContain(
      'eBay was last read 12 Oct; Zavvi&#x27;s sale page last gave a deal 30 Sep.',
    )
    expect(html).toContain('checked from Retailers')
  })

  // AS3 (MK61-01, UX62-01): 264 of 287 live sale cards stored the shop's picture and drew the
  // grey placeholder, because the card drew only a matched film's poster.
  const shopOnly: Deal = {
    ...deal,
    id: '3f2504e0-4f89-11d3-9a0c-0305e82c3306',
    retailer: '101 Films',
    title: 'Harbour Lights (1961) Limited Edition Blu-ray with Booklet and Reversible Sleeve',
    url: 'https://101-films-store.com/products/harbour-lights',
    imageUrl: 'https://101-films-store.com/cdn/shop/files/harbour-lights.jpg?v=1&width=600',
    movieId: null,
    tmdbId: null,
    posterPath: null,
  }

  it('draws a shop deal\'s own picture when it has no film poster — AS3', () => {
    const html = markup(<DealsPage />, [shopOnly])

    expect(html).toContain(`src="${shopOnly.imageUrl?.replaceAll('&', '&amp;')}"`)
    expect(html).toContain(`alt="${shopOnly.title} picture"`)
    expect(html).toContain('loading="lazy"')
    // No referrer goes to the shop's image host.
    expect(html).toMatch(/referrer[pP]olicy="no-referrer"/)
    expect(html).not.toContain('/placeholder-poster.svg')
  })

  it('still draws the film\'s poster when the deal has one — AS3', () => {
    const html = markup(<DealsPage />, [{ ...shopOnly, movieId: deal.movieId, posterPath: '/harbour.jpg' }])

    expect(html).toContain('https://image.tmdb.org/t/p/w342/harbour.jpg')
    expect(html).not.toContain('harbour-lights.jpg')
  })

  it('keeps the film\'s poster for an eBay find, never the listing\'s photo — AS3', () => {
    const html = markup(<DealsPage />, [{ ...ebayFind, posterPath: null, imageUrl: 'https://i.ebayimg.com/images/g/x/s-l1600.jpg' }])

    expect(html).not.toContain('i.ebayimg.com')
    expect(html).toContain('/placeholder-poster.svg')
  })

  it('wraps a shop\'s title to two lines instead of cutting it to one — AS3', () => {
    const html = markup(<DealsPage />, [shopOnly])

    expect(html).toMatch(/<h3 class="[^"]*line-clamp-2[^"]*">/)
    expect(html).not.toMatch(/<h3 class="[^"]*truncate[^"]*">/)
    expect(html).toContain('with Booklet and Reversible Sleeve')
  })

  it('says only upgrades are searched while nothing is on Wanted — AS3', () => {
    const line = 'Nothing is on Wanted, so only upgrades are searched on eBay.'

    expect(markup(<DealsPage />, [shopOnly], { wantedEmpty: true })).toContain(line)
    expect(markup(<DealsPage />, [shopOnly], { wantedEmpty: false })).not.toContain(line)
    // An API before AS3 says nothing, so neither does the page.
    expect(markup(<DealsPage />, [shopOnly])).not.toContain(line)
  })
})
