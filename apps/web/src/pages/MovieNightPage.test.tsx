// @vitest-environment happy-dom
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { cleanup, fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import { MemoryRouter, Route, Routes } from 'react-router'
import { afterEach, describe, expect, it, vi } from 'vitest'

const mocks = vi.hoisted(() => ({
  createMovieNight: vi.fn(),
  endMovieNight: vi.fn(),
  fetchMovieNights: vi.fn(),
  joinMovieNight: vi.fn(),
  // AC5: the Cinema trips section's read; no trips, so the section is not drawn.
  fetchCinemaTrips: vi.fn().mockResolvedValue({ upcoming: [], past: [] }),
  posterUrl: (path: string | null) => path ?? '/placeholder-poster.svg',
  // AE10: the start form's genre filter reads TMDB's list.
  TMDB_GENRES: [{ id: 27, name: 'Horror' }, { id: 878, name: 'Science Fiction' }],
}))

vi.mock('@/lib/api', () => mocks)
vi.mock('@/lib/movie-night-api', () => mocks)

vi.mock('@/context/auth', () => ({
  useAuth: () => ({ profile: { id: 'p', displayName: 'Craig', role: 'admin', hasPin: true, onboardingCompleted: true } }),
}))

import MovieNightPage from './MovieNightPage'

function renderPage() {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false }, mutations: { retry: false } } })
  render(
    <QueryClientProvider client={client}>
      <MemoryRouter initialEntries={['/movie-night']}>
        <Routes>
          <Route path="/movie-night" element={<MovieNightPage />} />
          <Route path="/movie-night/:id" element={<p>The night</p>} />
        </Routes>
      </MemoryRouter>
    </QueryClientProvider>,
  )
}

afterEach(() => {
  cleanup()
  vi.clearAllMocks()
})

describe('MovieNightPage — Batch V3', () => {
  it('starts a night with "Start movie night", not "Start swiping" (#228)', async () => {
    // A night is its list of films, with no deck to swipe.
    mocks.fetchMovieNights.mockResolvedValue({ items: [], total: 0 })
    mocks.createMovieNight.mockResolvedValue({ id: '3f2504e0-4f89-41d3-9a0c-0305e82c3401' })
    renderPage()

    expect(screen.queryByRole('button', { name: /Start swiping/ })).toBeNull()
    // Start waits for the people, so it is pressed once they are in (AJ1).
    const start = await screen.findByRole('button', { name: 'Start movie night' })
    await waitFor(() => expect((start as HTMLButtonElement).disabled).toBe(false))
    fireEvent.click(start)

    await waitFor(() => expect(mocks.createMovieNight).toHaveBeenCalledWith({}))
    expect(await screen.findByText('The night')).not.toBeNull()
  })
})


it('converts an optional planned local time into a UTC instant', async () => {
  mocks.fetchMovieNights.mockResolvedValue({ items: [], total: 0 })
  mocks.createMovieNight.mockResolvedValue({ id: '3f2504e0-4f89-41d3-9a0c-0305e82c3401' })
  renderPage()
  const input = screen.getByLabelText('Planned date and time (optional)')
  fireEvent.change(input, { target: { value: '2026-07-10T20:30' } })
  // Start waits for the people, so it is pressed once they are in (AJ1).
  const start = screen.getByRole('button', { name: 'Start movie night' })
  await waitFor(() => expect((start as HTMLButtonElement).disabled).toBe(false))
  fireEvent.click(start)
  await waitFor(() => expect(mocks.createMovieNight).toHaveBeenCalledWith({}, new Date('2026-07-10T20:30').toISOString()))
})

describe('MovieNightPage — AC4', () => {
  const night = (n: number, changes: Record<string, unknown>) => ({
    id: `3f2504e0-4f89-41d3-9a0c-0305e82c34${String(n).padStart(2, '0')}`, status: 'open', filters: {}, inviteToken: 'a'.repeat(16),
    invitePath: `/movie-night/join/${'a'.repeat(16)}`, participantCount: 1, plannedStart: null, createdAt: '2026-11-01T18:00:00Z', endedAt: null,
    people: [], invitable: [], match: null, ...changes,
  })

  it('folds ended and past nights under "Past nights (n)", closed, with open and planned on top', async () => {
    vi.spyOn(Date, 'now').mockReturnValue(Date.parse('2026-11-05T12:00:00Z'))
    mocks.fetchMovieNights.mockResolvedValue({
      items: [
        night(1, { status: 'ended', createdAt: '2026-10-20T18:00:00Z', endedAt: '2026-10-20T23:00:00Z' }),
        night(2, { plannedStart: '2026-11-07T19:30:00Z' }),
        night(3, { createdAt: '2026-11-04T18:00:00Z' }),
        night(4, { plannedStart: '2026-10-30T19:30:00Z' }),
        night(5, { plannedStart: '2026-11-05T20:00:00Z' }),
        night(6, { status: 'ended', createdAt: '2026-10-25T18:00:00Z', endedAt: '2026-10-25T23:00:00Z' }),
      ],
      total: 6,
    })
    renderPage()
    const open = await screen.findByRole('list', { name: 'Open and planned movie nights' })
    // The soonest planned first, then an open night with no time.
    expect(within(open).getAllByRole('link').map((link) => link.getAttribute('href')?.slice(-2))).toEqual(['05', '02', '03'])
    const fold = screen.getByText('Past nights (3)').closest('details')!
    expect(fold.open).toBe(false)
    expect(within(fold).getAllByRole('link').map((link) => link.getAttribute('href')?.slice(-2))).toEqual(['04', '06', '01'])
    // A past night still opens from the fold.
    fireEvent.click(screen.getByText('Past nights (3)'))
    expect(fold.open).toBe(true)
    vi.restoreAllMocks()
  })

  it('sets "Plan a cinema trip" beside "Start a movie night", opening At the cinema', async () => {
    mocks.fetchMovieNights.mockResolvedValue({ items: [], total: 0 })
    renderPage()
    const plan = await screen.findByRole('region', { name: 'Plan a cinema trip' })
    const start = screen.getByRole('heading', { name: 'Start a movie night' }).closest('section')!
    expect(plan.parentElement).toBe(start.parentElement)
    // AF3 (#372, snag 8): the bare address, which since AF3 opens on All films, All days.
    expect(within(plan).getByRole('link', { name: 'See what’s on' }).getAttribute('href')).toBe('/movie-night/cinema')
    expect(screen.queryByText(/Past nights/)).toBeNull()
  })

  it('is two views, At home and At the cinema, with the one open marked', async () => {
    mocks.fetchMovieNights.mockResolvedValue({ items: [], total: 0 })
    renderPage()
    const views = within(screen.getByRole('navigation', { name: 'Movie night views' }))
    expect(views.getByRole('link', { name: 'At home' }).getAttribute('aria-current')).toBe('page')
    expect(views.getByRole('link', { name: 'At the cinema' }).getAttribute('href')).toBe('/movie-night/cinema')
    expect(views.getByRole('link', { name: 'At the cinema' }).getAttribute('aria-current')).toBeNull()
  })
})

describe('MovieNightPage — AC5 cinema trips (#345)', () => {
  it('lists upcoming trips below the nights and folds the past ones, closed', async () => {
    const { tripFixture } = await import('./cinema-trip-fixture')
    mocks.fetchMovieNights.mockResolvedValue({ items: [], total: 0 })
    const past = tripFixture({ id: '00000000-0000-4000-8000-000000000777', status: 'cancelled', cancelledAtUtc: '2026-11-02T10:00:00Z' })
    mocks.fetchCinemaTrips.mockResolvedValueOnce({ upcoming: [tripFixture()], past: [past] })
    renderPage()
    const trips = await screen.findByRole('region', { name: 'Cinema trips' })
    const upcoming = within(trips).getByRole('list', { name: 'Upcoming cinema trips' })
    expect(within(upcoming).getByRole('link').getAttribute('href')).toBe('/movie-night/trips/00000000-0000-4000-8000-000000000700')
    expect(within(upcoming).getByText('Tue 3 Nov · 21:00 · ODEON Kilmarnock')).toBeTruthy()
    const fold = within(trips).getByText('Past trips (1)').closest('details')
    expect(fold?.hasAttribute('open')).toBe(false)
  })

  it('names on a trip’s card anybody the app has not told (AL3, #422)', async () => {
    mocks.fetchMovieNights.mockResolvedValue({ items: [], total: 0 })
    const { tripFixture } = await import('./cinema-trip-fixture')
    const trip = tripFixture()
    mocks.fetchCinemaTrips.mockResolvedValueOnce({
      upcoming: [tripFixture({ invitees: trip.invitees.map((person) => (person.isYou ? person : { ...person, told: { state: 'notTold', at: null, why: 'noPhone' } })) })], past: [],
    })
    renderPage()
    const card = await screen.findByRole('link', { name: /A returning favourite/ })
    expect(card.textContent).toContain('1 going · 1 no reply yet · Alex not told yet')
  })

  it('draws no Cinema trips section with no trips', async () => {
    mocks.fetchMovieNights.mockResolvedValue({ items: [], total: 0 })
    renderPage()
    await screen.findByRole('heading', { name: 'Your movie nights' })
    await waitFor(() => expect(mocks.fetchCinemaTrips).toHaveBeenCalled())
    expect(screen.queryByRole('region', { name: 'Cinema trips' })).toBeNull()
  })
})

describe('MovieNightPage — AE10 (#355)', () => {
  const MARK = '22222222-2222-4222-8222-222222222222'

  it('picks who is watching as it starts, nobody ticked, and the button says who it asks (A)', async () => {
    mocks.fetchMovieNights.mockResolvedValue({ items: [], total: 0, people: [{ id: MARK, displayName: 'Mark' }] })
    mocks.createMovieNight.mockResolvedValue({ id: '3f2504e0-4f89-41d3-9a0c-0305e82c3401' })
    renderPage()

    const mark = await screen.findByRole('checkbox', { name: 'Mark' })
    expect((mark as HTMLInputElement).checked).toBe(false)
    fireEvent.click(mark)
    fireEvent.click(screen.getByRole('button', { name: 'Start and ask Mark' }))

    await waitFor(() => expect(mocks.createMovieNight).toHaveBeenCalledWith({}, undefined, [MARK]))
  })

  it('starts with the filters that matter on the night, and no year box (B)', async () => {
    mocks.fetchMovieNights.mockResolvedValue({ items: [], total: 0, people: [] })
    mocks.createMovieNight.mockResolvedValue({ id: '3f2504e0-4f89-41d3-9a0c-0305e82c3401' })
    renderPage()

    expect(screen.queryByText('Nothing older than')).toBeNull()
    fireEvent.click(await screen.findByRole('checkbox', { name: 'Under two hours' }))
    fireEvent.click(screen.getByRole('checkbox', { name: '4K' }))
    fireEvent.change(screen.getByRole('combobox', { name: 'Genre' }), { target: { value: 'Horror' } })
    fireEvent.click(screen.getByRole('button', { name: 'Start movie night' }))

    await waitFor(() =>
      expect(mocks.createMovieNight).toHaveBeenCalledWith({ underTwoHours: true, fourK: true, genre: 'Horror' }),
    )
  })
})

it('holds Start until the people arrive, since three or more make the list taller (AJ1)', async () => {
  let answer!: (value: unknown) => void
  mocks.fetchMovieNights.mockReturnValue(new Promise((resolve) => { answer = resolve }))
  renderPage()

  await screen.findByRole('list', { name: 'Who you can ask' })
  expect((screen.getByRole('button', { name: 'Start movie night' }) as HTMLButtonElement).disabled).toBe(true)
  answer({
    items: [],
    total: 0,
    people: [
      { id: '22222222-2222-4222-8222-222222222222', displayName: 'Mark' },
      { id: '33333333-3333-4333-8333-333333333333', displayName: 'Sam' },
    ],
  })
  expect(await screen.findByRole('checkbox', { name: 'Sam' })).not.toBeNull()
  expect((screen.getByRole('button', { name: 'Start movie night' }) as HTMLButtonElement).disabled).toBe(false)
})

it('keeps one row’s room for who is watching while it loads, so Start does not move (AE10)', async () => {
  let answer!: (value: unknown) => void
  mocks.fetchMovieNights.mockReturnValue(new Promise((resolve) => { answer = resolve }))
  renderPage()

  const waiting = await screen.findByRole('list', { name: 'Who you can ask' })
  expect(within(waiting).getAllByRole('listitem')).toHaveLength(1)
  expect(waiting.querySelector('li')?.className).toContain('min-h-12')
  answer({ items: [], total: 0, people: [{ id: '22222222-2222-4222-8222-222222222222', displayName: 'Mark' }] })
  expect(await screen.findByRole('checkbox', { name: 'Mark' })).not.toBeNull()
  expect(screen.queryByRole('list', { name: 'Who you can ask' })).toBeNull()
})
