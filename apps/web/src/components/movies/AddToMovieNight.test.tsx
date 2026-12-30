// @vitest-environment happy-dom
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { cleanup, fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import { MemoryRouter, Route, Routes } from 'react-router'
import { afterEach, beforeAll, expect, it, vi } from 'vitest'
import { AddToMovieNight } from './AddToMovieNight'

const mocks = vi.hoisted(() => ({ createMovieNight: vi.fn(), fetchMovieNights: vi.fn(), suggestMovieNightFilm: vi.fn() }))
vi.mock('@/lib/movie-night-api', () => mocks)
// Nobody here has a photo.
vi.mock('@/lib/api', async (original) => ({ ...(await original<typeof import('@/lib/api')>()), fetchProfilePhoto: () => Promise.resolve(null) }))
vi.mock('@/context/auth', () => ({ useAuth: () => ({ profile: { id: 'craig', displayName: 'Craig', role: 'admin' } }) }))
/** Whoever is reading, on a night they can make. */
const people = [{ id: 'craig', displayName: 'Craig' }, { id: 'mark', displayName: 'Mark' }]
const MARK = { id: 'mark', displayName: 'Mark' }
// The app loads this sheet as it is opened. Loaded here first: on a busy computer the load alone can
// take longer than a test waits for what it draws.
beforeAll(async () => { await import('@/components/movie-night/StartNightSheet') })
afterEach(() => { cleanup(); vi.resetAllMocks() })
/** It stays on the film's page, says which night took the film, and links to it (AT1, #474). */
async function stays() {
  expect((await screen.findByRole('link', { name: 'View the night' })).getAttribute('href')).toMatch(/^\/movie-night\//)
  expect(screen.getByRole('status').textContent).toContain('Added to ')
  expect(screen.queryByText('Opened the night')).toBeNull()
}
function show(client = new QueryClient({ defaultOptions: { queries: { retry: false }, mutations: { retry: false } } })) {
  render(<QueryClientProvider client={client}>
    <MemoryRouter><Routes><Route path="/" element={<AddToMovieNight film={{ movieId: 'film' }} title="Heat" />} /><Route path="/movie-night/:id" element={<p>Opened the night</p>} /></Routes></MemoryRouter>
  </QueryClientProvider>)
}
it('lets the person choose between open nights and adds the owned film to that night', async () => {
  mocks.fetchMovieNights.mockResolvedValue({ items: [
    { id: 'one', status: 'open', people, createdAt: new Date().toISOString(), plannedStart: null },
    { id: 'two', status: 'open', people, createdAt: '2026-10-25T19:00:00Z', plannedStart: '2036-11-01T20:00:00Z' },
    { id: 'ended', status: 'ended', people, createdAt: '2026-10-25T17:00:00Z' },
  ] })
  mocks.suggestMovieNightFilm.mockResolvedValue({ items: [], total: 0 })
  show()
  fireEvent.change(await screen.findByRole('combobox', { name: 'Which movie night' }), { target: { value: 'two' } })
  // Each by when it is and who it is with, then a new one (AL5, #422).
  expect(screen.getAllByRole('option').map((option) => option.textContent)).toEqual(['Tonight with Mark', 'Sat 1 Nov 2036 with Mark', 'A new movie night'])
  fireEvent.click(screen.getByRole('button', { name: 'Add to movie night' }))
  await waitFor(() => expect(mocks.suggestMovieNightFilm).toHaveBeenCalledWith('two', { movieId: 'film' }))
  await stays()
})
it('starts a night with the film on it first when none is open (AL5, #422)', async () => {
  mocks.fetchMovieNights.mockResolvedValue({ items: [{ id: 'one', status: 'ended', people }], people: [MARK] })
  mocks.createMovieNight.mockResolvedValue({ id: 'new', people, createdAt: new Date().toISOString(), plannedStart: null, status: 'open' })
  show()
  fireEvent.click(await screen.findByRole('button', { name: 'Start a movie night' }))
  const sheet = within(await screen.findByRole('dialog', { name: 'Start a movie night' }))
  expect(sheet.getByText('Heat goes on it first, as your idea and your pick.')).not.toBeNull()
  fireEvent.click(await sheet.findByRole('checkbox', { name: 'Mark' }))
  fireEvent.click(sheet.getByRole('button', { name: 'Start and ask Mark' }))
  await waitFor(() => expect(mocks.createMovieNight).toHaveBeenCalledWith({}, undefined, ['mark'], { movieId: 'film' }))
  await stays()
  expect(mocks.suggestMovieNightFilm).not.toHaveBeenCalled()
})
it('starts another while one is open, if that is what is picked (AL5, #422)', async () => {
  mocks.fetchMovieNights.mockResolvedValue({ items: [{ id: 'one', status: 'open', people, createdAt: new Date().toISOString(), plannedStart: null }], people: [MARK] })
  show()
  fireEvent.change(await screen.findByRole('combobox', { name: 'Which movie night' }), { target: { value: 'new' } })
  fireEvent.click(screen.getByRole('button', { name: 'Start a movie night' }))
  expect(await screen.findByRole('dialog', { name: 'Start a movie night' })).not.toBeNull()
  expect(mocks.suggestMovieNightFilm).not.toHaveBeenCalled()
})
it('is one button from the first moment, and offers to start one if the night it names has ended by the tap (AL5, #422)', async () => {
  let answer!: (value: unknown) => void
  mocks.fetchMovieNights.mockReturnValueOnce(new Promise((resolve) => { answer = resolve })).mockResolvedValue({ items: [], people: [MARK] })
  show()
  // Nothing arrives under a thumb as the nights load.
  expect(screen.getByRole('button', { name: 'Add to movie night' })).not.toBeNull()
  answer({ items: [{ id: 'one', status: 'open', people, createdAt: new Date().toISOString(), plannedStart: null }], people: [MARK] })
  // Which night comes after the button, so it stays where it is.
  const which = await screen.findByRole('combobox', { name: 'Which movie night' })
  const add = screen.getByRole('button', { name: 'Add to movie night' })
  expect(add.compareDocumentPosition(which) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy()
  fireEvent.click(add)
  expect(await screen.findByRole('dialog', { name: 'Start a movie night' })).not.toBeNull()
  expect(mocks.suggestMovieNightFilm).not.toHaveBeenCalled()
})
it('keeps Start waiting in the sheet until who can be asked is known (AJ1, #411)', async () => {
  let answer!: (value: unknown) => void
  mocks.fetchMovieNights.mockResolvedValueOnce({ items: [], people: [] }).mockReturnValue(new Promise((resolve) => { answer = resolve }))
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } })
  show(client)
  const open = await screen.findByRole('button', { name: 'Start a movie night' })
  client.removeQueries({ queryKey: ['movie-nights'] })
  fireEvent.click(open)
  const sheet = within(await screen.findByRole('dialog', { name: 'Start a movie night' }))
  // One row's height while they load, so Start does not move as they arrive (AE10, CI on 11 Nov).
  const waiting = await sheet.findByRole('list', { name: 'Who you can ask' })
  expect(waiting.querySelector('li')?.className).toContain('min-h-12')
  expect((sheet.getByRole('button', { name: 'Start a movie night' }) as HTMLButtonElement).disabled).toBe(true)
  answer({ items: [], people: [MARK] })
  expect(await sheet.findByRole('checkbox', { name: 'Mark' })).not.toBeNull()
  expect(sheet.getByRole('button', { name: 'Choose who’s in' })).not.toBeNull()
})
it('adds to the night just started, not an older one from a list read before it (13 Nov)', async () => {
  const older = { id: 'older', status: 'open', people, createdAt: '2026-11-13T19:00:00Z', plannedStart: null }
  const started = { id: 'started', status: 'open', people, createdAt: '2026-11-13T20:00:00Z', plannedStart: null }
  // The page opens on the old list; by the tap, the API lists the new night first.
  mocks.fetchMovieNights.mockResolvedValueOnce({ items: [older] }).mockResolvedValue({ items: [started, older] })
  mocks.suggestMovieNightFilm.mockResolvedValue({ items: [], total: 0 })
  show()
  await screen.findByRole('combobox', { name: 'Which movie night' })
  fireEvent.click(screen.getByRole('button', { name: 'Add to movie night' }))
  await waitFor(() => expect(mocks.suggestMovieNightFilm).toHaveBeenCalledWith('started', { movieId: 'film' }))
  await stays()
})
it('leaves nothing behind that the film may have changed: its list is the new one and the night is read again (AL2)', async () => {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false, staleTime: 300_000 } } })
  client.setQueryData(['movie-night', 'one'], { id: 'one', match: null })
  mocks.fetchMovieNights.mockResolvedValue({ items: [{ id: 'one', status: 'open', people, createdAt: '2026-10-25T18:00:00Z', plannedStart: null }] })
  mocks.suggestMovieNightFilm.mockResolvedValue({ items: [{ suggestionId: 's' }], total: 1 })
  show(client)
  fireEvent.click(await screen.findByRole('button', { name: 'Add to movie night' }))
  await stays()
  expect(client.getQueryData(['movie-night-candidates', 'one'])).toEqual({ items: [{ suggestionId: 's' }], total: 1 })
  // Adding a film is picking it, which can complete a match.
  expect(client.getQueryState(['movie-night', 'one'])?.isInvalidated).toBe(true)
})
it('does not offer a night whose film is settled, or one you said you can’t make (AL4, #422)', async () => {
  mocks.fetchMovieNights.mockResolvedValue({ items: [
    { id: 'settled', status: 'open', people, settled: { film: { title: 'Heat' } }, createdAt: '2026-12-19T19:00:00Z', plannedStart: null },
    { id: 'out', status: 'open', people: [{ id: 'craig', displayName: 'Craig', cantMakeIt: true }], createdAt: '2026-12-19T18:00:00Z', plannedStart: null },
  ] })
  show()
  expect(await screen.findByRole('button', { name: 'Start a movie night' })).not.toBeNull()
  expect(screen.queryByRole('button', { name: 'Add to movie night' })).toBeNull()
  expect(screen.queryByRole('combobox')).toBeNull()
})
