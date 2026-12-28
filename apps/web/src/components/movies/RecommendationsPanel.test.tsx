// @vitest-environment happy-dom
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { cleanup, fireEvent, render, screen } from '@testing-library/react'
import { MemoryRouter } from 'react-router'
import { afterEach, expect, it, vi } from 'vitest'

const { fetchRecommendationsMock } = vi.hoisted(() => ({ fetchRecommendationsMock: vi.fn() }))
vi.mock('@/lib/api', async (importOriginal) => ({
  ...(await importOriginal<typeof import('@/lib/api')>()),
  fetchRecommendations: fetchRecommendationsMock,
}))

import { RecommendationsPanel } from './RecommendationsPanel'

const MOVIE = '3f2504e0-4f89-41d3-9a0c-0305e82c3602'

afterEach(() => {
  cleanup()
  vi.clearAllMocks()
})

it('falls back to the placeholder in the same box when a poster fails (#467)', async () => {
  fetchRecommendationsMock.mockResolvedValue({
    movieId: MOVIE,
    ownedCount: 0,
    unavailable: false,
    items: [{ tmdbId: 539, title: 'Psycho', year: 1960, overview: '', posterPath: '/psycho.jpg', ownership: 'unowned', movieId: null }],
  })
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } })
  render(
    <QueryClientProvider client={client}>
      <MemoryRouter>
        <RecommendationsPanel movieId={MOVIE} />
      </MemoryRouter>
    </QueryClientProvider>,
  )
  const picture = (await screen.findByText('Psycho')).closest('li')!.querySelector('img')!
  expect(picture.getAttribute('src')).toBe('https://image.tmdb.org/t/p/w185/psycho.jpg')
  // Not on the shelf, so it is still drawn faded, and the box holds the ratio.
  for (const name of ['aspect-[2/3]', 'w-full', 'rounded', 'opacity-70']) expect(picture.parentElement!.classList).toContain(name)

  fireEvent.error(picture)
  expect(picture.getAttribute('src')).toBe('/placeholder-poster.svg')
})
