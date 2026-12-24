// @vitest-environment happy-dom
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { cleanup, fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import { MemoryRouter, Route, Routes } from 'react-router'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

const mocks = vi.hoisted(() => ({
  createMovieNight: vi.fn(),
  fetchMovieNights: vi.fn(),
  joinMovieNight: vi.fn(),
  // AC5: the reader's trips, which open the cinema view and fold away at its foot since AR1 (#449).
  fetchCinemaTrips: vi.fn(),
  posterUrl: (path: string | null) => path ?? '/placeholder-poster.svg',
  // AE10: the start form's genre filter reads TMDB's list.
  TMDB_GENRES: [{ id: 27, name: 'Horror' }, { id: 878, name: 'Science Fiction' }],
}))

vi.mock('@/lib/api', () => mocks)
vi.mock('@/lib/movie-night-api', () => mocks)

// AR1 (#449): the programme itself has its own tests; here it only has to be there, between the
// trips and the past trips.
vi.mock('@/components/cinemas/AtTheCinema', () => ({
  AtTheCinema: () => <section aria-label="At the cinema"><h2>This week</h2></section>,
}))

vi.mock('@/context/auth', () => ({
  useAuth: () => ({ profile: { id: 'p', displayName: 'Craig', role: 'admin', hasPin: true, onboardingCompleted: true } }),
}))

import MovieNightPage from './MovieNightPage'

const MARK = { id: '22222222-2222-4222-8222-222222222222', displayName: 'Mark' }
const SAM = { id: '33333333-3333-4333-8333-333333333333', displayName: 'Sam' }
const NEW_NIGHT = '3f2504e0-4f89-41d3-9a0c-0305e82c3401'

function renderPage(path = '/movie-night') {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false }, mutations: { retry: false } } })
  render(
    <QueryClientProvider client={client}>
      <MemoryRouter initialEntries={[path]}>
        <Routes>
          <Route path="/movie-night" element={<MovieNightPage />} />
          <Route path="/movie-night/cinema" element={<MovieNightPage view="cinema" />} />
          <Route path="/movie-night/:id" element={<p>The night</p>} />
        </Routes>
      </MemoryRouter>
    </QueryClientProvider>,
  )
}

const night = (n: number, changes: Record<string, unknown> = {}) => ({
  id: `3f2504e0-4f89-41d3-9a0c-0305e82c34${String(n).padStart(2, '0')}`, status: 'open', filters: {}, inviteToken: 'a'.repeat(16),
  invitePath: `/movie-night/join/${'a'.repeat(16)}`, participantCount: 1, plannedStart: null, createdAt: '2026-11-01T18:00:00Z', endedAt: null,
  people: [{ id: 'p', displayName: 'Craig', isIn: true, added: 0 }], invitable: [], match: null, settled: null, watched: null, startedById: 'p', ...changes,
})
const film = (title: string) => ({ suggestionId: title, movieId: title, title, year: 1995, posterPath: null, runtimeMinutes: 100, places: [], loggedAt: null })
/** An ended night which came to a film, with Mark. */
const over = (n: number, title: string, on: string) =>
  night(n, { status: 'ended', createdAt: `${on}T19:00:00Z`, endedAt: `${on}T23:00:00Z`, match: film(title), people: [{ id: 'p', displayName: 'Craig', isIn: true, added: 1 }, { ...MARK, isIn: true, added: 1 }] })
const opened = (list: HTMLElement) => within(list).getAllByRole('link').map((link) => link.getAttribute('href')?.slice(-2))

beforeEach(() => {
  mocks.fetchMovieNights.mockResolvedValue({ items: [], total: 0, people: [MARK, SAM] })
  mocks.fetchCinemaTrips.mockResolvedValue({ upcoming: [], past: [] })
  mocks.createMovieNight.mockResolvedValue({ id: NEW_NIGHT })
})
afterEach(() => {
  cleanup()
  vi.restoreAllMocks()
  vi.resetAllMocks()
})

describe('MovieNightPage — what is coming up leads (AL5, #422)', () => {
  it('opens on the open nights, then starting one, then past nights, with no cinema trip (AR1, #449)', async () => {
    vi.spyOn(Date, 'now').mockReturnValue(Date.parse('2026-11-05T12:00:00Z'))
    const { tripFixture } = await import('./cinema-trip-fixture')
    mocks.fetchMovieNights.mockResolvedValue({ items: [night(5, { plannedStart: '2026-11-05T20:00:00Z' }), over(1, 'The Exorcist', '2026-10-11')], total: 2, people: [MARK] })
    mocks.fetchCinemaTrips.mockResolvedValue({ upcoming: [tripFixture()], past: [tripFixture({ id: '00000000-0000-4000-8000-000000000777', status: 'cancelled', cancelledAtUtc: '2026-11-02T10:00:00Z' })] })
    renderPage()

    const coming = await screen.findByRole('list', { name: 'Coming up' })
    expect(within(coming).getAllByRole('link').map((link) => link.getAttribute('href'))).toEqual([`/movie-night/${night(5).id}`])
    expect(screen.getAllByRole('heading', { level: 2 }).map((heading) => heading.textContent)).toEqual(['Coming up', 'Start a movie night', 'Past nights'])
    // AR1: the trips are on the cinema view, upcoming and past; this view does not even ask.
    expect(screen.queryByText(/Past trips/)).toBeNull()
    expect(screen.queryByText('Tue 3 Nov · 21:00 · ODEON Kilmarnock')).toBeNull()
    expect(mocks.fetchCinemaTrips).not.toHaveBeenCalled()
    // Its own view is the switch above, so the card that also led there has gone.
    expect(screen.queryByText('Plan a cinema trip')).toBeNull()
    expect(screen.getByRole('link', { name: 'At the cinema' }).getAttribute('href')).toBe('/movie-night/cinema')
  })

  it('puts tonight’s first, then the soonest planned, then any left open; a planned day that has gone is past (AC4)', async () => {
    vi.spyOn(Date, 'now').mockReturnValue(Date.parse('2026-11-05T12:00:00Z'))
    mocks.fetchMovieNights.mockResolvedValue({
      items: [
        night(1, { status: 'ended', createdAt: '2026-10-20T18:00:00Z', endedAt: '2026-10-20T23:00:00Z' }),
        night(2, { plannedStart: '2026-11-07T19:30:00Z' }),
        night(3, { createdAt: '2026-11-03T18:00:00Z' }),
        night(4, { plannedStart: '2026-10-30T19:30:00Z' }),
        night(5, { plannedStart: '2026-11-05T20:00:00Z' }),
        night(6, { status: 'ended', createdAt: '2026-10-25T18:00:00Z', endedAt: '2026-10-25T23:00:00Z' }),
      ],
      total: 6, people: [],
    })
    renderPage()
    expect(opened(await screen.findByRole('list', { name: 'Coming up' }))).toEqual(['05', '02', '03'])
    // None of the three came to a film, so they are folded, closed, and still open from there.
    const fold = screen.getByText('Nights with no film (3)').closest('details')!
    expect(fold.open).toBe(false)
    expect(opened(fold)).toEqual(['04', '06', '01'])
    fireEvent.click(screen.getByText('Nights with no film (3)'))
    expect(fold.open).toBe(true)
  })

  it('names past nights by their film, the latest first, five of them until all are asked for', async () => {
    vi.spyOn(Date, 'now').mockReturnValue(Date.parse('2026-11-20T12:00:00Z'))
    mocks.fetchMovieNights.mockResolvedValue({ items: [1, 2, 3, 4, 5, 6].map((n) => over(n, `Film ${String(n)}`, `2026-11-0${String(n)}`)), total: 6, people: [] })
    renderPage()
    const past = await screen.findByRole('list', { name: 'Past nights' })
    expect(within(past).getAllByRole('link').map((link) => link.textContent)).toEqual([6, 5, 4, 3, 2].map((n) => `Film ${String(n)}${String(n)} Nov, with Mark`))
    fireEvent.click(screen.getByRole('button', { name: 'Show all 6' }))
    expect(opened(past)).toEqual(['06', '05', '04', '03', '02', '01'])
    expect(screen.queryByRole('button', { name: /Show all/ })).toBeNull()
  })

  it('draws only what there is: with nothing yet, how a night goes and the way to start one', async () => {
    renderPage()
    expect(await screen.findByRole('heading', { name: 'Start a movie night' })).not.toBeNull()
    expect(screen.getByText('Everyone picks from the same films. When you all pick the same one, that’s the film.')).not.toBeNull()
    expect(screen.queryByText(/Coming up|Past nights|Past trips|Nights with no film/)).toBeNull()
  })

  it('names on a trip’s card anybody the app has not told (AL3, #422)', async () => {
    const { tripFixture } = await import('./cinema-trip-fixture')
    const trip = tripFixture()
    mocks.fetchCinemaTrips.mockResolvedValue({
      upcoming: [tripFixture({ invitees: trip.invitees.map((person) => (person.isYou ? person : { ...person, told: { state: 'notTold', at: null, why: 'noPhone' } })) })], past: [],
    })
    renderPage('/movie-night/cinema')
    const card = await screen.findByRole('link', { name: /A returning favourite/ })
    expect(card.textContent).toContain('1 going · 1 no reply yet · Alex not told yet')
  })

  it('says on a trip’s card whether tickets are booked, and nothing on a past one (AN1, #430)', async () => {
    const { CRAIG, ticketFixture, tripFixture } = await import('./cinema-trip-fixture')
    const booked = tripFixture({ id: '00000000-0000-4000-8000-000000000778', tickets: [ticketFixture({ profileId: CRAIG, displayName: 'Craig' })] })
    mocks.fetchCinemaTrips.mockResolvedValue({
      upcoming: [tripFixture(), booked],
      past: [tripFixture({ id: '00000000-0000-4000-8000-000000000777', status: 'past' })],
    })
    renderPage('/movie-night/cinema')
    const [unbooked, done] = await screen.findAllByRole('link', { name: /A returning favourite, Tue 3 Nov/ })
    expect(document.getElementById(unbooked!.getAttribute('aria-describedby') ?? '')?.textContent).toBe('Tickets not booked yet')
    expect(document.getElementById(done!.getAttribute('aria-describedby') ?? '')?.textContent).toBe('Tickets booked')
  })

  it('draws nothing until the nights have been read, so nothing moves under a thumb (CI, 11 Nov, 15 Dec)', async () => {
    let nights!: (value: unknown) => void
    mocks.fetchMovieNights.mockReturnValue(new Promise((resolve) => { nights = resolve }))
    renderPage()
    expect(screen.getByText('Loading your movie nights')).not.toBeNull()
    await waitFor(() => expect(mocks.fetchMovieNights).toHaveBeenCalled())
    expect(screen.queryByRole('button', { name: 'Choose who’s in' })).toBeNull()
    nights({ items: [], total: 0, people: [MARK] })
    expect(await screen.findByRole('checkbox', { name: 'Mark' })).not.toBeNull()
    expect(screen.queryByText('Loading your movie nights')).toBeNull()
  })

  it('says when the trips could not be read on the cinema view, and keeps the programme (AR1, #449)', async () => {
    mocks.fetchCinemaTrips.mockRejectedValue(new Error('Trips are down'))
    renderPage('/movie-night/cinema')
    expect(await screen.findByText('Cinema trips unavailable')).not.toBeNull()
    expect(screen.getByRole('region', { name: 'At the cinema' })).not.toBeNull()
  })

  it('opens the cinema view on the reader’s trips, then the programme, then the past trips folded (AR1, #449)', async () => {
    const { tripFixture } = await import('./cinema-trip-fixture')
    mocks.fetchCinemaTrips.mockResolvedValue({ upcoming: [tripFixture()], past: [tripFixture({ id: '00000000-0000-4000-8000-000000000777', status: 'cancelled', cancelledAtUtc: '2026-11-02T10:00:00Z' })] })
    renderPage('/movie-night/cinema')
    const yours = await screen.findByRole('list', { name: 'Your trips' })
    expect(within(yours).getAllByRole('link').map((link) => link.getAttribute('href'))).toEqual(['/movie-night/trips/00000000-0000-4000-8000-000000000700'])
    expect(within(yours).getByText('Tue 3 Nov · 21:00 · ODEON Kilmarnock')).toBeTruthy()
    expect(screen.getAllByRole('heading', { level: 2 }).map((heading) => heading.textContent)).toEqual(['Your trips', 'This week'])
    const past = screen.getByText('Past trips (1)').closest('details')!
    expect(past.hasAttribute('open')).toBe(false)
    // In page order: the trips, the programme, the fold.
    const programme = screen.getByRole('region', { name: 'At the cinema' })
    expect(yours.compareDocumentPosition(programme) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy()
    expect(programme.compareDocumentPosition(past) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy()
    // At home and Start a movie night are not on this view.
    expect(screen.queryByRole('heading', { name: 'Start a movie night' })).toBeNull()
  })

  it('draws no trips section on the cinema view with none (AR1, #449)', async () => {
    renderPage('/movie-night/cinema')
    expect(await screen.findByRole('region', { name: 'At the cinema' })).not.toBeNull()
    await waitFor(() => expect(mocks.fetchCinemaTrips).toHaveBeenCalled())
    expect(screen.queryByText(/Your trips|Past trips/)).toBeNull()
  })

  it('says when the nights could not be read, and tries again', async () => {
    mocks.fetchMovieNights.mockRejectedValueOnce(new Error('Nights are down'))
    renderPage()
    expect(await screen.findByText('Your movie nights could not be loaded')).not.toBeNull()
    fireEvent.click(screen.getByRole('button', { name: 'Try again' }))
    expect(await screen.findByRole('checkbox', { name: 'Mark' })).not.toBeNull()
  })

  it('is two views, At home and At the cinema, with the one open marked', async () => {
    renderPage()
    const views = within(screen.getByRole('navigation', { name: 'Movie night views' }))
    expect(views.getByRole('link', { name: 'At home' }).getAttribute('aria-current')).toBe('page')
    expect(views.getByRole('link', { name: 'At the cinema' }).getAttribute('href')).toBe('/movie-night/cinema')
    expect(views.getByRole('link', { name: 'At the cinema' }).getAttribute('aria-current')).toBeNull()
  })
})

describe('MovieNightPage — starting one (AL5, #422)', () => {
  it('asks who is in with nobody ticked, and the button says who it asks (AE10, A)', async () => {
    renderPage()
    const mark = await screen.findByRole('checkbox', { name: 'Mark' })
    expect((mark as HTMLInputElement).checked).toBe(false)
    expect((screen.getByRole('button', { name: 'Choose who’s in' }) as HTMLButtonElement).disabled).toBe(true)
    fireEvent.click(mark)
    fireEvent.click(screen.getByRole('checkbox', { name: 'Sam' }))
    // A night is its list of films, with no deck to swipe (#228).
    expect(screen.queryByRole('button', { name: /swiping/ })).toBeNull()
    fireEvent.click(screen.getByRole('button', { name: 'Start and ask Mark and Sam' }))

    await waitFor(() => expect(mocks.createMovieNight).toHaveBeenCalledWith({}, undefined, [MARK.id, SAM.id], undefined))
    expect(await screen.findByText('The night')).not.toBeNull()
  })

  it('still starts one when there is nobody to ask', async () => {
    mocks.fetchMovieNights.mockResolvedValue({ items: [], total: 0, people: [] })
    renderPage()
    fireEvent.click(await screen.findByRole('button', { name: 'Start a movie night' }))
    await waitFor(() => expect(mocks.createMovieNight).toHaveBeenCalledWith({}, undefined, [], undefined))
  })

  it('keeps the filters behind "Narrow it down", which says what is on, and has no year box (AE10, B)', async () => {
    renderPage()
    const narrow = await screen.findByRole('button', { name: 'Narrow it down Any film' })
    expect(screen.queryByRole('checkbox', { name: 'Under two hours' })).toBeNull()
    expect(screen.queryByText('Nothing older than')).toBeNull()
    fireEvent.click(narrow)
    fireEvent.click(screen.getByRole('checkbox', { name: 'Under two hours' }))
    fireEvent.click(screen.getByRole('checkbox', { name: '4K' }))
    fireEvent.change(screen.getByRole('combobox', { name: 'Genre' }), { target: { value: 'Horror' } })
    fireEvent.click(screen.getByRole('button', { name: 'Narrow it down Under two hours, 4K, Horror' }))
    expect(screen.queryByRole('checkbox', { name: 'Under two hours' })).toBeNull()

    fireEvent.click(screen.getByRole('checkbox', { name: 'Mark' }))
    fireEvent.click(screen.getByRole('button', { name: 'Start and ask Mark' }))
    await waitFor(() => expect(mocks.createMovieNight).toHaveBeenCalledWith({ underTwoHours: true, fourK: true, genre: 'Horror' }, undefined, [MARK.id], undefined))
  })

  it('is for tonight unless a date is picked, which is sent as a UTC instant', async () => {
    renderPage()
    fireEvent.click(await screen.findByRole('checkbox', { name: 'Mark' }))
    expect(screen.getByRole('button', { name: 'Tonight' }).getAttribute('aria-pressed')).toBe('true')
    expect(screen.queryByLabelText('Date and time')).toBeNull()

    // Eight tomorrow, to begin with.
    fireEvent.click(screen.getByRole('button', { name: 'Pick a date' }))
    expect((screen.getByLabelText('Date and time') as HTMLInputElement).value.endsWith('T20:00')).toBe(true)
    fireEvent.change(screen.getByLabelText('Date and time'), { target: { value: '2020-07-10T20:30' } })
    expect(screen.getByText('That time has gone. Pick one that’s still to come.')).not.toBeNull()
    expect((screen.getByRole('button', { name: 'Pick a date and time' }) as HTMLButtonElement).disabled).toBe(true)

    fireEvent.change(screen.getByLabelText('Date and time'), { target: { value: '2036-07-10T20:30' } })
    // A look at "Tonight" does not lose it.
    fireEvent.click(screen.getByRole('button', { name: 'Tonight' }))
    fireEvent.click(screen.getByRole('button', { name: 'Pick a date' }))
    fireEvent.click(screen.getByRole('button', { name: 'Start and ask Mark' }))
    await waitFor(() => expect(mocks.createMovieNight).toHaveBeenCalledWith({}, new Date('2036-07-10T20:30').toISOString(), [MARK.id], undefined))
  })

  it('says why one could not be started, and keeps what was chosen', async () => {
    mocks.createMovieNight.mockRejectedValue(new Error('Pick a time that is still to come'))
    renderPage()
    fireEvent.click(await screen.findByRole('checkbox', { name: 'Mark' }))
    fireEvent.click(screen.getByRole('button', { name: 'Start and ask Mark' }))
    expect((await screen.findByRole('alert')).textContent).toBe('Pick a time that is still to come')
    expect((screen.getByRole('checkbox', { name: 'Mark' }) as HTMLInputElement).checked).toBe(true)
  })
})
