// @vitest-environment happy-dom
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import { MemoryRouter, Route, Routes } from 'react-router'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import MovieNightWatchlistPage from './MovieNightWatchlistPage'

const mocks = vi.hoisted(() => ({
  deleteWatchlist: vi.fn(), fetchWatchlist: vi.fn(), fetchWatchlists: vi.fn(), leaveWatchlist: vi.fn(), updateWatchlist: vi.fn(),
}))
vi.mock('@/lib/movie-night-api', () => mocks)
vi.mock('@/components/movie-list/MovieList', () => ({ MovieList: () => null }))
vi.mock('@/context/auth', () => ({ useAuth: () => ({ profile: { id: 'craig', displayName: 'Craig' } }) }))

const YOU = { id: 'craig', displayName: 'Craig' }
const MARK = { id: 'mark', displayName: 'Mark' }
const watchlist = (changes: object = {}) => ({ id: 'w', name: 'Friday horrors', people: [YOU, MARK], films: 2, canManage: false, ...changes })

function renderPage() {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false }, mutations: { retry: false } } })
  const invalidated = vi.spyOn(client, 'invalidateQueries')
  render(
    <QueryClientProvider client={client}>
      <MemoryRouter initialEntries={['/movie-night/watchlists/w']}>
        <Routes>
          <Route path="/movie-night/watchlists/:id" element={<MovieNightWatchlistPage />} />
          <Route path="/movie-night" element={<p>The tab</p>} />
        </Routes>
      </MemoryRouter>
    </QueryClientProvider>,
  )
  return invalidated
}

beforeEach(() => {
  for (const call of Object.values(mocks)) call.mockReset()
  mocks.leaveWatchlist.mockResolvedValue(undefined)
})
afterEach(cleanup)

describe('leaving a watchlist (AV2, #479)', () => {
  it('is there for anybody on it, asks first, and goes back to the tab', async () => {
    mocks.fetchWatchlist.mockResolvedValue(watchlist())
    const invalidated = renderPage()
    fireEvent.click(await screen.findByRole('button', { name: 'Leave this watchlist' }))
    expect(screen.queryByRole('button', { name: 'Name and people' })).toBeNull()
    expect(screen.getByText('Films you added stay on it for the others.')).not.toBeNull()
    expect(mocks.leaveWatchlist).not.toHaveBeenCalled()
    // Opening it took it off Home, so Home is read again.
    await waitFor(() => expect(invalidated).toHaveBeenCalledWith({ queryKey: ['needs-you'] }))

    fireEvent.click(screen.getByRole('button', { name: 'Leave Friday horrors' }))
    expect(await screen.findByText('The tab')).not.toBeNull()
    expect(mocks.leaveWatchlist).toHaveBeenCalledWith('w')
  })

  it('tells its maker who looks after it next, and the last one on it that it goes', async () => {
    mocks.fetchWatchlist.mockResolvedValue(watchlist({ canManage: true }))
    renderPage()
    fireEvent.click(await screen.findByRole('button', { name: 'Leave this watchlist' }))
    expect(screen.getByText(/Whoever has been on it longest looks after it next\.$/)).not.toBeNull()
    cleanup()

    mocks.fetchWatchlist.mockResolvedValue(watchlist({ canManage: true, people: [YOU] }))
    renderPage()
    fireEvent.click(await screen.findByRole('button', { name: 'Leave this watchlist' }))
    expect(screen.getByText('You’re the only one on it, so it’s deleted.')).not.toBeNull()
  })

  it('says so when it did not work, and stays', async () => {
    mocks.fetchWatchlist.mockResolvedValue(watchlist())
    mocks.leaveWatchlist.mockRejectedValue(new Error('You are still on the watchlist. Try again.'))
    renderPage()
    fireEvent.click(await screen.findByRole('button', { name: 'Leave this watchlist' }))
    fireEvent.click(screen.getByRole('button', { name: 'Leave Friday horrors' }))
    expect((await screen.findByRole('alert')).textContent).toBe('You are still on the watchlist. Try again.')
  })
})
