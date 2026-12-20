// @vitest-environment happy-dom
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { cleanup, render, screen } from '@testing-library/react'
import { MemoryRouter, Route, Routes } from 'react-router'
import { afterEach, describe, expect, it, vi } from 'vitest'

const api = vi.hoisted(() => ({ joinMovieNight: vi.fn() }))
vi.mock('@/lib/movie-night-api', async (importOriginal) => ({ ...(await importOriginal<typeof import('@/lib/movie-night-api')>()), ...api }))

import { ApiError } from '@/lib/api'
import { MovieNightJoinPage } from './MovieNightPage'

function setup() {
  render(
    <QueryClientProvider client={new QueryClient({ defaultOptions: { queries: { retry: false } } })}>
      <MemoryRouter initialEntries={['/movie-night/join/long-private-invite-token']}>
        <Routes>
          <Route path="/movie-night/join/:token" element={<MovieNightJoinPage />} />
          <Route path="/movie-night/:id" element={<p>The night</p>} />
        </Routes>
      </MemoryRouter>
    </QueryClientProvider>,
  )
}

afterEach(() => { cleanup(); vi.clearAllMocks() })

describe('opening a movie night’s link', () => {
  it('lands on the night', async () => {
    api.joinMovieNight.mockResolvedValue({ id: 'n1' })
    setup()
    expect(await screen.findByText('The night')).toBeTruthy()
  })

  it('says the night is over, and how to start one, not that the link is wrong (AL3, #422)', async () => {
    api.joinMovieNight.mockRejectedValue(new ApiError('That movie night is over', 410))
    setup()
    expect(await screen.findByText('That movie night is over')).toBeTruthy()
    expect(screen.getByText('The link worked until it ended. You can start one of your own.')).toBeTruthy()
    expect(screen.getByRole('link', { name: 'Start a movie night' }).getAttribute('href')).toBe('/movie-night')
    expect(screen.queryByText('Invite unavailable')).toBeNull()
  })

  it('still says so when there is no such link', async () => {
    api.joinMovieNight.mockRejectedValue(new ApiError('That invite is not valid', 404))
    setup()
    expect(await screen.findByText('Invite unavailable')).toBeTruthy()
    expect(screen.getByText('That invite is not valid')).toBeTruthy()
  })
})
