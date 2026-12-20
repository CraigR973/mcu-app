// @vitest-environment happy-dom
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import { MemoryRouter, Route, Routes } from 'react-router'
import { afterEach, expect, it, vi } from 'vitest'
import { AddToMovieNight } from './AddToMovieNight'

const mocks = vi.hoisted(() => ({ fetchMovieNights: vi.fn(), suggestMovieNightFilm: vi.fn() }))
vi.mock('@/lib/movie-night-api', () => mocks)
vi.mock('@/context/auth', () => ({ useAuth: () => ({ profile: { id: 'craig', displayName: 'Craig', role: 'admin' } }) }))
/** Whoever is reading, on a night they can make. */
const people = [{ id: 'craig' }]
afterEach(() => { cleanup(); vi.clearAllMocks() })
function show(client = new QueryClient({ defaultOptions: { queries: { retry: false } } })) {
  render(<QueryClientProvider client={client}>
    <MemoryRouter><Routes><Route path="/" element={<AddToMovieNight movieId="film" />} /><Route path="/movie-night/:id" element={<p>Opened the night</p>} /></Routes></MemoryRouter>
  </QueryClientProvider>)
}
it('lets the person choose between open nights and adds the owned film to that night', async () => {
  mocks.fetchMovieNights.mockResolvedValue({ items: [
    { id: 'one', status: 'open', people, createdAt: '2026-10-25T18:00:00Z', plannedStart: null },
    { id: 'two', status: 'open', people, createdAt: '2026-10-25T19:00:00Z', plannedStart: '2026-11-01T20:00:00Z' },
    { id: 'ended', status: 'ended', people, createdAt: '2026-10-25T17:00:00Z' },
  ] })
  mocks.suggestMovieNightFilm.mockResolvedValue({ items: [], total: 0 })
  show()
  fireEvent.change(await screen.findByRole('combobox', { name: 'Which movie night' }), { target: { value: 'two' } })
  expect(screen.getAllByRole('option')).toHaveLength(2)
  fireEvent.click(screen.getByRole('button', { name: 'Add to movie night' }))
  await waitFor(() => expect(mocks.suggestMovieNightFilm).toHaveBeenCalledWith('two', { movieId: 'film' }))
  expect(await screen.findByText('Opened the night')).not.toBeNull()
})
it('offers no action when all nights have ended', async () => {
  mocks.fetchMovieNights.mockResolvedValue({ items: [{ id: 'one', status: 'ended', people }] })
  show()
  await waitFor(() => expect(mocks.fetchMovieNights).toHaveBeenCalled())
  expect(screen.queryByRole('button', { name: 'Add to movie night' })).toBeNull()
})
it('adds to the night just started, not an older one from a list read before it (13 Nov)', async () => {
  const older = { id: 'older', status: 'open', people, createdAt: '2026-11-13T19:00:00Z', plannedStart: null }
  const started = { id: 'started', status: 'open', people, createdAt: '2026-11-13T20:00:00Z', plannedStart: null }
  // The page opens on the old list; by the tap, the API lists the new night first.
  mocks.fetchMovieNights.mockResolvedValueOnce({ items: [older] }).mockResolvedValue({ items: [started, older] })
  mocks.suggestMovieNightFilm.mockResolvedValue({ items: [], total: 0 })
  show()
  fireEvent.click(await screen.findByRole('button', { name: 'Add to movie night' }))
  await waitFor(() => expect(mocks.suggestMovieNightFilm).toHaveBeenCalledWith('started', { movieId: 'film' }))
  expect(await screen.findByText('Opened the night')).not.toBeNull()
})
it('leaves nothing behind that the film may have changed: its list is the new one and the night is read again (AL2)', async () => {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false, staleTime: 300_000 } } })
  client.setQueryData(['movie-night', 'one'], { id: 'one', match: null })
  mocks.fetchMovieNights.mockResolvedValue({ items: [{ id: 'one', status: 'open', people, createdAt: '2026-10-25T18:00:00Z', plannedStart: null }] })
  mocks.suggestMovieNightFilm.mockResolvedValue({ items: [{ suggestionId: 's' }], total: 1 })
  show(client)
  fireEvent.click(await screen.findByRole('button', { name: 'Add to movie night' }))
  expect(await screen.findByText('Opened the night')).not.toBeNull()
  expect(client.getQueryData(['movie-night-candidates', 'one'])).toEqual({ items: [{ suggestionId: 's' }], total: 1 })
  // Adding a film is picking it, which can complete a match.
  expect(client.getQueryState(['movie-night', 'one'])?.isInvalidated).toBe(true)
})
it('does not offer a night whose film is settled, or one you said you can’t make (AL4, #422)', async () => {
  mocks.fetchMovieNights.mockResolvedValue({ items: [
    { id: 'settled', status: 'open', people, settled: { film: { title: 'Heat' } }, createdAt: '2026-12-19T19:00:00Z', plannedStart: null },
    { id: 'out', status: 'open', people: [{ id: 'craig', cantMakeIt: true }], createdAt: '2026-12-19T18:00:00Z', plannedStart: null },
  ] })
  show()
  await waitFor(() => expect(mocks.fetchMovieNights).toHaveBeenCalled())
  expect(screen.queryByRole('button', { name: 'Add to movie night' })).toBeNull()
})
