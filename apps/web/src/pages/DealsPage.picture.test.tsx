// @vitest-environment happy-dom
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { cleanup, fireEvent, render, screen } from '@testing-library/react'
import { MemoryRouter } from 'react-router'
import { afterEach, describe, expect, it, vi } from 'vitest'

import type { Deal } from '@/lib/api'

vi.mock('@/context/auth', () => ({
  useAuth: () => ({ profile: { id: 'p1', displayName: 'The admin', role: 'admin' } }),
}))

const { default: DealsPage } = await import('./DealsPage')

afterEach(() => {
  cleanup()
})

const shopOnly: Deal = {
  id: '3f2504e0-4f89-11d3-9a0c-0305e82c3307',
  retailer: 'Arrow Video',
  title: 'Night Shift Double Bill Limited Edition Blu-ray',
  url: 'https://www.arrowfilms.com/p/night-shift-double-bill/1/',
  imageUrl: 'https://shop-images.example/night-shift.jpg',
  formatCode: 'blu_ray',
  price: '18.00',
  wasPrice: '24.99',
  currency: 'GBP',
  discountPercent: 28,
  discountBacked: true,
  seenHigherOn: '2026-12-20',
  rrp: null,
  shopSaysWas: null,
  samePriceSince: null,
  multibuy: null,
  multibuyEach: null,
  movieId: null,
  tmdbId: null,
  posterPath: null,
  genres: [],
  firstSeenAt: '2026-12-24T03:02:00Z',
  lastSeenAt: '2026-12-25T03:02:00Z',
  usualSources: null,
  soldListingsUrl: null,
  condition: null,
  usualListings: null,
}

describe('DealsPage, a shop picture that does not load — AS3', () => {
  it('falls back to the placeholder', () => {
    const client = new QueryClient({ defaultOptions: { queries: { retry: false, staleTime: Infinity } } })
    client.setQueryData(['deals', {}], { items: [shopOnly], total: 1, retailers: ['Arrow Video'], genres: [] })
    render(
      <QueryClientProvider client={client}>
        <MemoryRouter>
          <DealsPage />
        </MemoryRouter>
      </QueryClientProvider>,
    )

    const picture = screen.getByAltText(`${shopOnly.title} picture`)
    expect(picture.getAttribute('src')).toBe(shopOnly.imageUrl)
    fireEvent.error(picture)

    expect(screen.queryByAltText(`${shopOnly.title} picture`)).toBeNull()
    expect(screen.getByAltText(`${shopOnly.title} poster`).getAttribute('src')).toBe('/placeholder-poster.svg')
  })
})
