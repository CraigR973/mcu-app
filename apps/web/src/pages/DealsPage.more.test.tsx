// @vitest-environment happy-dom
import { QueryClientProvider } from '@tanstack/react-query'
import { act, cleanup, configure, fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import { MemoryRouter, useLocation } from 'react-router'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import type { Deal } from '@/lib/api'
import { createQueryClient } from '@/lib/query-client'

vi.mock('@/context/auth', () => ({
  useAuth: () => ({ profile: { id: 'p1', displayName: 'The admin', role: 'admin' } }),
}))

const { default: DealsPage } = await import('./DealsPage')

// A step here draws up to 130 cards: under 0.1 s on an idle machine, but past the usual one second
// on a busy CI runner, which failed the first run. Each wait still ends the moment the page says
// what is expected of it; it only gives up later.
configure({ asyncUtilTimeout: 10_000 })
vi.setConfig({ testTimeout: 30_000 })

/**
 * Deals reaches every deal (#469). The API here is a stand-in that does what the real one does:
 * it filters, sends the first 60 or as many as it is asked for, and leaves out what is dismissed.
 */
const deals: Deal[] = Array.from({ length: 130 }, (_, n) => ({
  id: `00000000-0000-4000-8000-${String(n).padStart(12, '0')}`,
  retailer: n % 13 === 0 ? 'Harbour Discs' : 'Lantern Films',
  title: `Film ${String(n).padStart(3, '0')}`,
  url: `https://shop.example/${n}`,
  imageUrl: null,
  formatCode: 'blu_ray',
  price: '9.99',
  wasPrice: null,
  currency: 'GBP',
  discountPercent: null,
  discountBacked: true,
  seenHigherOn: null,
  rrp: null,
  shopSaysWas: null,
  samePriceSince: null,
  multibuy: null,
  multibuyEach: null,
  movieId: `10000000-0000-4000-8000-${String(n).padStart(12, '0')}`,
  tmdbId: null,
  posterPath: null,
  genres: [],
  firstSeenAt: '2026-12-29T03:02:00Z',
  lastSeenAt: '2026-12-29T03:02:00Z',
  usualSources: null,
  soldListingsUrl: null,
  condition: null,
  usualListings: null,
}))

let dismissed: Set<string>
/** The list requests made, as the API sees them. */
let asked: string[]
let offline: boolean
/** Every 120-long list's answer waits here once a case holds them: read when it was asked for,
 *  sent when the case lets it go. */
let held: (() => void)[] | null

const json = (body: unknown) => new Response(JSON.stringify(body), { headers: { 'Content-Type': 'application/json' } })

async function api(input: RequestInfo | URL): Promise<Response> {
  if (offline) throw new TypeError('Failed to fetch')
  const url = new URL(String(input), 'http://localhost')
  const gone = /\/deals\/([^/]+)\/dismiss$/.exec(url.pathname)
  if (gone) {
    dismissed.add(String(gone[1]))
    return json(deals.find((deal) => deal.id === gone[1]))
  }
  asked.push(url.search)
  const live = deals.filter((deal) => !dismissed.has(deal.id))
  const shop = url.searchParams.get('retailer')
  const found = live.filter((deal) => !shop || deal.retailer === shop)
  const answer = json({
    items: found.slice(0, Number(url.searchParams.get('limit') ?? 60)),
    total: found.length,
    retailers: ['Harbour Discs', 'Lantern Films'],
    genres: [],
  })
  if (!held || url.searchParams.get('limit') !== '120') return answer
  const waiting = held
  return new Promise((resolve) => { waiting.push(() => resolve(answer)) })
}

let address = ''
function Address() {
  const { pathname, search } = useLocation()
  address = pathname + search
  return null
}

function open(at = '/deals') {
  const client = createQueryClient()
  render(
    <QueryClientProvider client={client}>
      <MemoryRouter initialEntries={[at]}>
        <DealsPage />
        <Address />
      </MemoryRouter>
    </QueryClientProvider>,
  )
  return client
}

const titles = () => screen.getAllByRole('article').map((card) => within(card).getByRole('heading').textContent)
const names = (from: number, to: number, shop?: string) =>
  deals.filter((deal) => !shop || deal.retailer === shop).slice(from, to).map((deal) => deal.title)
const more = () => screen.getByRole('button', { name: 'Show more' })
const card = (title: string) => screen.getByRole('heading', { name: title }).closest('article') as HTMLElement

beforeEach(() => {
  dismissed = new Set()
  asked = []
  offline = false
  held = null
  vi.stubGlobal('fetch', vi.fn(api))
})
afterEach(() => {
  cleanup()
  vi.unstubAllGlobals()
})

describe('DealsPage — Show more (#469)', () => {
  it('brings the next 60 until none are left, then goes, and the count says so each time', async () => {
    open()
    await screen.findByText('60 of 130 deals.')
    expect(titles()).toEqual(names(0, 60))

    fireEvent.click(more())
    await screen.findByText('120 of 130 deals.')
    expect(titles()).toEqual(names(0, 120))
    // The button is below the 60 it added. The focus goes to the first of them, not past them.
    expect(document.activeElement).toBe(card('Film 060'))

    fireEvent.click(more())
    await screen.findByText('130 deals.')
    expect(titles()).toEqual(names(0, 130))
    expect(screen.queryByRole('button', { name: 'Show more' })).toBeNull()

    // The first 60 are asked for as every build before this one asks for them.
    expect(asked).toEqual(['', '?limit=120', '?limit=180'])
  })

  it('works inside a filter, and a changed filter starts again at the first 60', async () => {
    open()
    await screen.findByText('60 of 130 deals.')
    fireEvent.click(screen.getByRole('button', { name: 'Lantern Films' }))
    await screen.findByText('60 of 120 deals matching your filters.')
    fireEvent.click(more())
    await screen.findByText('120 deals matching your filters.')
    expect(titles()).toEqual(names(0, 120, 'Lantern Films'))
    expect(asked.at(-1)).toBe('?retailer=Lantern+Films&limit=120')

    fireEvent.click(screen.getByRole('button', { name: 'Harbour Discs' }))
    await screen.findByText('10 deals matching your filters.')
    expect(screen.queryByRole('button', { name: 'Show more' })).toBeNull()

    // Back to a filter whose longer list is still held: its first 60, not the 120 it was opened to.
    fireEvent.click(screen.getByRole('button', { name: 'Lantern Films' }))
    await screen.findByText('60 of 120 deals matching your filters.')
    fireEvent.click(screen.getByRole('button', { name: 'Clear filters' }))
    await screen.findByText('60 of 130 deals.')
    expect(address).toBe('/deals')
  })

  it('keeps every deal on show when the next 60 cannot be fetched, says so, and tries again', async () => {
    open()
    await screen.findByText('60 of 130 deals.')
    offline = true
    fireEvent.click(more())
    // The app asks once more, a second later, before it says so.
    expect((await screen.findByRole('alert')).textContent).not.toBe('')
    expect(titles()).toEqual(names(0, 60))
    expect(address).toBe('/deals')

    offline = false
    fireEvent.click(more())
    await screen.findByText('120 of 130 deals.')
    expect(screen.queryByRole('alert')).toBeNull()
  })

  it('takes a dismissed deal out and keeps as many on show', async () => {
    open('/deals?shown=120')
    await screen.findByText('120 of 130 deals.')
    fireEvent.click(within(card('Film 090')).getByRole('button', { name: 'Not interested' }))
    await screen.findByText('120 of 129 deals.')
    expect(titles()).toEqual(names(0, 121).filter((title) => title !== 'Film 090'))
  })

  it('does not bring back a deal dismissed while the next 60 were on their way', async () => {
    open()
    await screen.findByText('60 of 130 deals.')
    held = []
    fireEvent.click(more())
    await waitFor(() => expect(held).toHaveLength(1))
    fireEvent.click(within(card('Film 010')).getByRole('button', { name: 'Not interested' }))
    // That answer was read before the dismissal, so they are asked for again. The list the reader
    // is in stays on show meanwhile, without the deal.
    await waitFor(() => expect(held).toHaveLength(2))
    await screen.findByText('60 of 129 deals.')
    expect(titles()).toEqual(names(0, 61).filter((title) => title !== 'Film 010'))
    held.forEach((send) => send())
    await screen.findByText('120 of 129 deals.')
    expect(titles()).toEqual(names(0, 121).filter((title) => title !== 'Film 010'))
  })

  it('opens nothing for a filter that was changed while its next 60 were on their way', async () => {
    const client = open()
    await screen.findByText('60 of 130 deals.')
    held = []
    fireEvent.click(more())
    await waitFor(() => expect(held).toHaveLength(1))
    fireEvent.click(screen.getByRole('button', { name: 'Lantern Films' }))
    await screen.findByText('60 of 120 deals matching your filters.')
    await act(async () => {
      held?.forEach((send) => send())
      await waitFor(() => expect(client.getQueryData(['deals', { limit: 120 }])).toBeDefined())
    })
    expect(address).toBe('/deals?shop=Lantern+Films')
    expect(titles()).toEqual(names(0, 60, 'Lantern Films'))
  })

  it('opens at the filter and the length its address holds, which is what Back returns to', async () => {
    open()
    await screen.findByText('60 of 130 deals.')
    fireEvent.click(screen.getByRole('button', { name: 'Lantern Films' }))
    await screen.findByText('60 of 120 deals matching your filters.')
    fireEvent.click(more())
    await screen.findByText('120 deals matching your filters.')
    expect(address).toBe('/deals?shop=Lantern+Films&shown=120')

    cleanup()
    asked = []
    open(address)
    await screen.findByText('120 deals matching your filters.')
    expect(asked).toEqual(['?retailer=Lantern+Films&limit=120'])
  })

  it('leaves out what an address holds that is not one of the page’s own choices', async () => {
    open('/deals?format=betamax&off=12&shown=75')
    await screen.findByText('60 of 130 deals.')
    expect(asked).toEqual([''])
  })
})
