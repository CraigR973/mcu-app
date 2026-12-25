// @vitest-environment happy-dom
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import { MemoryRouter } from 'react-router'
import { afterEach, describe, expect, it, vi } from 'vitest'

import WantedPage from './WantedPage'

const CRAIG_ID = '3f2504e0-4f89-11d3-9a0c-0305e82c3310'
const MARK_ID = '3f2504e0-4f89-11d3-9a0c-0305e82c3311'
const ADMIN = { id: CRAIG_ID, displayName: 'Craig', role: 'admin' }
const VIEWER = { id: MARK_ID, displayName: 'Mark', role: 'viewer' }

/** Who is signed in. The admin unless a case says otherwise (AH1, #397). */
const auth = vi.hoisted(() => ({ profile: null as null | { id: string; displayName: string; role: string } }))

vi.mock('@/context/auth', () => ({
  useAuth: () => ({ profile: auth.profile ?? { id: '3f2504e0-4f89-11d3-9a0c-0305e82c3310', displayName: 'Craig', role: 'admin' } }),
}))

const MOVIE_ID = '3f2504e0-4f89-11d3-9a0c-0305e82c3301'
const WANTED_ID = '3f2504e0-4f89-11d3-9a0c-0305e82c3302'


/** One wanted film with every buying preference set — so a wipe is visible. */
const EXISTING = {
  id: WANTED_ID,
  movieId: MOVIE_ID,
  movieTitle: 'The Fall Guy',
  year: 2024,
  posterPath: '/fall-guy.jpg',
  preferredFormat: '4k_uhd',
  preferredEdition: 'Steelbook',
  maxPrice: '20',
  currency: 'GBP',
  isActive: true,
  notes: null,
  ownedAlready: false,
  addedAt: '2026-09-09T12:00:00Z',
}

/** Lists `EXISTING`, and answers any PUT with the same row so the call can be inspected. */
function listThenCapture() {
  return vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
    if (init?.method === 'PUT') {
      return new Response(JSON.stringify(EXISTING))
    }
    if (String(input).includes('/wanted')) {
      return new Response(JSON.stringify({ items: [EXISTING], total: 1, activeCount: 1 }))
    }
    return new Response(JSON.stringify({ items: [], total: 0, activeCount: 0 }))
  })
}

function renderPage() {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } })
  render(
    <QueryClientProvider client={client}>
      <MemoryRouter>
        <WantedPage />
      </MemoryRouter>
    </QueryClientProvider>,
  )
}

afterEach(() => {
  cleanup()
  localStorage.clear()
  vi.unstubAllGlobals()
  auth.profile = null
})

describe('WantedPage', () => {
  it('lets an admin search for one film and add it with buying preferences', async () => {
    const fetchMock = vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
      const url = String(input)
      if (url.includes('/tmdb/search')) {
        return new Response(JSON.stringify({
          query: 'The Fall Guy',
          results: [{
            tmdbId: 746036,
            title: 'The Fall Guy',
            year: 2024,
            overview: 'A stuntman searches for a missing star.',
            posterPath: '/fall-guy.jpg',
            inCollection: false,
            movieId: null,
          }],
        }))
      }
      if (url.endsWith('/wanted') && init?.method === 'POST') {
        return new Response(JSON.stringify({
          id: WANTED_ID,
          movieId: MOVIE_ID,
          movieTitle: 'The Fall Guy',
          year: 2024,
          posterPath: '/fall-guy.jpg',
          preferredFormat: '4k_uhd',
          preferredEdition: 'Steelbook',
          maxPrice: '20',
          currency: 'GBP',
          isActive: true,
          notes: null,
          ownedAlready: false,
          addedAt: '2026-09-09T12:00:00Z',
        }), { status: 201 })
      }
      return new Response(JSON.stringify({ items: [], total: 0, activeCount: 0 }))
    })
    vi.stubGlobal('fetch', fetchMock)
    renderPage()

    fireEvent.change(screen.getByLabelText('Search for a wanted film'), {
      target: { value: 'The Fall Guy' },
    })
    fireEvent.click(screen.getByRole('button', { name: 'Search' }))
    expect(await screen.findByText('The Fall Guy')).not.toBeNull()

    fireEvent.change(screen.getByLabelText('Preferred format'), {
      target: { value: '4k_uhd' },
    })
    fireEvent.change(screen.getByLabelText('Preferred edition'), {
      target: { value: 'Steelbook' },
    })
    fireEvent.change(screen.getByLabelText('Maximum price in pounds'), {
      target: { value: '20' },
    })
    fireEvent.click(screen.getByRole('button', { name: 'Add' }))

    await waitFor(() => {
      const post = fetchMock.mock.calls.find(([, init]) => init?.method === 'POST')
      expect(post).toBeDefined()
      expect(JSON.parse(String(post?.[1]?.body))).toMatchObject({
        tmdbId: 746036,
        preferredFormat: '4k_uhd',
        preferredEdition: 'Steelbook',
        maxPrice: '20',
      })
    })
  })

  /**
   * `PUT /wanted/{id}` replaces the row, and every field on its request model defaults to
   * `null`. Sending `{ isActive }` alone wiped the format, edition, maximum price and
   * notes on every press of "Stop looking" — silently, in production. `DECISIONS.md` #123.
   */
  it('keeps the buying preferences when an admin stops looking for a film', async () => {
    const fetchMock = listThenCapture()
    vi.stubGlobal('fetch', fetchMock)
    renderPage()

    fireEvent.click(await screen.findByRole('button', { name: 'Stop looking' }))

    await waitFor(() => {
      const put = fetchMock.mock.calls.find(([, init]) => init?.method === 'PUT')
      expect(put).toBeDefined()
      expect(JSON.parse(String(put?.[1]?.body))).toEqual({
        preferredFormat: '4k_uhd',
        preferredEdition: 'Steelbook',
        maxPrice: '20',
        currency: 'GBP',
        isActive: false,
        notes: null,
      })
    })
  })

  it('lets an admin set a maximum price on a film already on the list', async () => {
    const fetchMock = listThenCapture()
    vi.stubGlobal('fetch', fetchMock)
    renderPage()

    fireEvent.click(await screen.findByRole('button', { name: 'Set a maximum price for The Fall Guy' }))
    fireEvent.change(screen.getByLabelText('Maximum price for The Fall Guy'), {
      target: { value: '14' },
    })
    fireEvent.click(screen.getByRole('button', { name: 'Save' }))

    await waitFor(() => {
      const put = fetchMock.mock.calls.find(([, init]) => init?.method === 'PUT')
      expect(put).toBeDefined()
      // The new limit, and everything else exactly as it was.
      expect(JSON.parse(String(put?.[1]?.body))).toEqual({
        preferredFormat: '4k_uhd',
        preferredEdition: 'Steelbook',
        maxPrice: '14',
        currency: 'GBP',
        isActive: true,
        notes: null,
      })
    })
  })

  it('clears the limit when the field is emptied, rather than sending an empty string', async () => {
    const fetchMock = listThenCapture()
    vi.stubGlobal('fetch', fetchMock)
    renderPage()

    fireEvent.click(await screen.findByRole('button', { name: 'Set a maximum price for The Fall Guy' }))
    fireEvent.change(screen.getByLabelText('Maximum price for The Fall Guy'), {
      target: { value: '  ' },
    })
    fireEvent.click(screen.getByRole('button', { name: 'Save' }))

    await waitFor(() => {
      const put = fetchMock.mock.calls.find(([, init]) => init?.method === 'PUT')
      expect(JSON.parse(String(put?.[1]?.body)).maxPrice).toBeNull()
    })
  })
})

describe('WantedPage — reviews (Batch V9)', () => {
  it("shows a want's reviews as links under it", async () => {
    const reviewed = {
      ...EXISTING,
      reviews: [
        {
          site: 'bluray_com',
          siteName: 'Blu-ray.com',
          url: 'https://www.blu-ray.com/movies/The-Fall-Guy-4K-Blu-ray/350000/',
          formatCode: '4k_uhd',
          title: 'The Fall Guy 4K Blu-ray',
          description: 'The Fall Guy 4K Blu-ray Release Date July 30, 2024.',
          scores: [{ heading: 'Overall', score: 4.5 }],
          overall: 4.5,
          outOf: 5,
          scoresReadAt: '2026-10-03T02:20:00Z',
          note: null,
        },
      ],
    }
    vi.stubGlobal(
      'fetch',
      vi.fn(async (input: RequestInfo | URL) => {
        if (String(input).includes('/wanted')) {
          return new Response(JSON.stringify({ items: [reviewed], total: 1, activeCount: 1 }))
        }
        return new Response(JSON.stringify({ items: [], total: 0, activeCount: 0 }))
      }),
    )
    renderPage()

    const link = await screen.findByRole('link', { name: 'Blu-ray.com (4K UHD)' })
    expect(link.getAttribute('href')).toBe('https://www.blu-ray.com/movies/The-Fall-Guy-4K-Blu-ray/350000/')
    expect(screen.getByText('4.5/5')).not.toBeNull()
  })
})


describe('WantedPage — shop prices (Batch X11)', () => {
  function stubWanted(items: unknown[]) {
    vi.stubGlobal(
      'fetch',
      vi.fn(async (input: RequestInfo | URL) => {
        if (String(input).includes('/wanted')) {
          return new Response(JSON.stringify({ items, total: items.length, activeCount: items.length }))
        }
        return new Response(JSON.stringify({ items: [], total: 0, activeCount: 0 }))
      }),
    )
  }

  it("shows each shop's latest price with the day it was seen, linked to the listing", async () => {
    stubWanted([
      {
        ...EXISTING,
        shopPrices: [
          {
            retailer: 'Second Sight',
            price: '17.99',
            currency: 'GBP',
            title: 'Dog Soldiers Standard Edition 4K UHD',
            url: 'https://secondsightfilms.co.uk/products/dog-soldiers',
            checkedAt: '2026-10-18T03:10:24Z',
          },
          {
            retailer: 'Zavvi',
            price: '40.99',
            currency: 'GBP',
            title: null,
            url: 'https://www.zavvi.com/dog-soldiers',
            checkedAt: '2026-10-12T03:00:00Z',
          },
        ],
      },
    ])
    renderPage()

    const second = await screen.findByRole('link', { name: /Second Sight/ })
    expect(second.getAttribute('href')).toBe('https://secondsightfilms.co.uk/products/dog-soldiers')
    expect(second.textContent).toContain('£17.99')
    expect(second.textContent).toContain('18 Oct')
    expect(second.textContent).toContain('Dog Soldiers Standard Edition 4K UHD')
    const zavvi = screen.getByRole('link', { name: /Zavvi/ })
    expect(zavvi.textContent).toContain('12 Oct')
  })

  it('says so when no shop has been priced yet, rather than showing nothing', async () => {
    stubWanted([EXISTING])
    renderPage()

    expect(await screen.findByText('No shop price found yet')).not.toBeNull()
  })

  // AJ2 (#411): the API sends a member no prices and no limit; the page says nothing of either.
  it('shows a member no shop prices and no price limit, not even "none found"', async () => {
    auth.profile = { id: '3f2504e0-4f89-11d3-9a0c-0305e82c3399', displayName: 'Sam', role: 'member' }
    stubWanted([{ ...EXISTING, maxPrice: null, shopPrices: [] }])
    renderPage()

    expect(await screen.findByText('The Fall Guy')).not.toBeNull()
    expect(screen.queryByText('No shop price found yet')).toBeNull()
    expect(screen.queryByText(/Up to £/)).toBeNull()
    expect(screen.queryByText(/£/)).toBeNull()
  })
})

describe('WantedPage — both people add (AH1, #397)', () => {
  const CRAIGS = { ...EXISTING, addedById: CRAIG_ID, addedByName: 'Craig' }
  const MARKS = {
    ...EXISTING,
    id: '3f2504e0-4f89-11d3-9a0c-0305e82c3303',
    movieId: '3f2504e0-4f89-11d3-9a0c-0305e82c3304',
    movieTitle: 'Dog Soldiers',
    addedById: MARK_ID,
    addedByName: 'Mark',
  }

  function stubList(items: unknown[]) {
    vi.stubGlobal(
      'fetch',
      vi.fn(async (input: RequestInfo | URL) => {
        if (String(input).includes('/wanted')) {
          return new Response(JSON.stringify({ items, total: items.length, activeCount: items.length }))
        }
        return new Response(JSON.stringify({ items: [], total: 0, activeCount: 0 }))
      }),
    )
  }

  it('offers a viewer the add form', async () => {
    auth.profile = VIEWER
    stubList([])
    renderPage()

    expect(await screen.findByRole('button', { name: 'Close add form' })).not.toBeNull()
    expect(screen.getByPlaceholderText(/Edition, e\.g\. Steelbook/)).not.toBeNull()
    expect(screen.queryByText(/Craig has not added/)).toBeNull()
  })

  // #398: until the owner's word on 24 Nov this was "his own want and none on the admin's".
  it("gives a viewer the controls on every want, the admin's included, and says whose each is", async () => {
    auth.profile = VIEWER
    stubList([CRAIGS, MARKS])
    renderPage()

    expect(await screen.findByText('Added by you')).not.toBeNull()
    expect(screen.getByText('Added by Craig')).not.toBeNull()
    expect(screen.getByRole('button', { name: 'Remove Dog Soldiers' })).not.toBeNull()
    expect(screen.getByRole('button', { name: 'Remove The Fall Guy' })).not.toBeNull()
    expect(screen.getByRole('button', { name: 'Set a maximum price for The Fall Guy' })).not.toBeNull()
  })

  it("gives the admin the controls on everyone's wants and says who added each", async () => {
    auth.profile = ADMIN
    stubList([CRAIGS, MARKS])
    renderPage()

    expect(await screen.findByText('Added by Mark')).not.toBeNull()
    expect(screen.getByText('Added by you')).not.toBeNull()
    expect(screen.getByRole('button', { name: 'Remove Dog Soldiers' })).not.toBeNull()
    expect(screen.getByRole('button', { name: 'Remove The Fall Guy' })).not.toBeNull()
  })
})

describe('WantedPage — the empty list, worded by access (AK2)', () => {
  function stubEmpty() {
    vi.stubGlobal('fetch', vi.fn(async () => new Response(JSON.stringify({ items: [], total: 0, activeCount: 0 }))))
  }

  it('tells a member what the list holds, offering no way to add to it', async () => {
    auth.profile = { id: '3f2504e0-4f89-11d3-9a0c-0305e82c3399', displayName: 'Sam', role: 'member' }
    stubEmpty()
    renderPage()

    expect(await screen.findByText('Titles still wanted for the collection will appear here.')).not.toBeNull()
    expect(screen.queryByText(/Add a title here/)).toBeNull()
    expect(screen.queryByRole('button', { name: 'Add a film' })).toBeNull()
  })

  it.each([['viewer', VIEWER], ['admin', ADMIN]] as const)('offers %s the two ways to add', async (_role, profile) => {
    auth.profile = profile
    stubEmpty()
    renderPage()

    expect(await screen.findByText(/Add a title here, or add a set’s missing films from/)).not.toBeNull()
    expect(screen.queryByText('Titles still wanted for the collection will appear here.')).toBeNull()
  })
})

describe('WantedPage — while nothing is on Wanted, say what that means for deals (AS3)', () => {
  const LINE = 'Nothing is on Wanted, so only upgrades are searched on eBay.'

  it.each([['viewer', VIEWER], ['admin', ADMIN]] as const)('tells %s only upgrades are searched', async (_role, profile) => {
    auth.profile = profile
    vi.stubGlobal('fetch', vi.fn(async () => new Response(JSON.stringify({ items: [], total: 0, activeCount: 0 }))))
    renderPage()

    expect(await screen.findByText(LINE)).not.toBeNull()
  })

  it('says nothing of it while a film is still sought', async () => {
    auth.profile = ADMIN
    vi.stubGlobal('fetch', listThenCapture())
    renderPage()

    expect(await screen.findByText('The Fall Guy')).not.toBeNull()
    expect(screen.queryByText(LINE)).toBeNull()
  })

  it('does not tell a member, who has no deals', async () => {
    auth.profile = { id: '3f2504e0-4f89-11d3-9a0c-0305e82c3399', displayName: 'A member', role: 'member' }
    vi.stubGlobal('fetch', vi.fn(async () => new Response(JSON.stringify({ items: [], total: 0, activeCount: 0 }))))
    renderPage()

    expect(await screen.findByText('Titles still wanted for the collection will appear here.')).not.toBeNull()
    expect(screen.queryByText(LINE)).toBeNull()
  })
})
