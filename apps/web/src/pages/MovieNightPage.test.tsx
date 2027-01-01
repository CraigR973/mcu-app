// @vitest-environment happy-dom
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { cleanup, fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import { MemoryRouter, Route, Routes } from 'react-router'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

const mocks = vi.hoisted(() => ({
  createMovieNight: vi.fn(),
  fetchMovieNights: vi.fn(),
  joinMovieNight: vi.fn(),
  addToMovieList: vi.fn(),
  upvoteListFilm: vi.fn(),
  fetchMovieList: vi.fn(),
  fetchMovieIdeas: vi.fn(),
  fetchWatchlists: vi.fn(),
  createWatchlist: vi.fn(),
  // AC5: the reader's trips, which open the cinema view and fold away at its foot since AR1 (#449).
  fetchCinemaTrips: vi.fn(),
  fetchCinemaFilms: vi.fn(),
  posterUrl: (path: string | null) => path ?? '/placeholder-poster.svg',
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
  people: [{ id: 'p', displayName: 'Craig', lastSeen: '2026-11-01T18:00:00Z', cantMakeIt: false }], invitable: [], match: null, settled: null, watched: null, startedById: 'p', ...changes,
})
const film = (title: string) => ({ suggestionId: title, movieId: title, title, year: 1995, posterPath: null, runtimeMinutes: 100, places: [], loggedAt: null })
/** An ended night which came to a film, with Mark. */
const over = (n: number, title: string, on: string) =>
  night(n, { status: 'ended', createdAt: `${on}T19:00:00Z`, endedAt: `${on}T23:00:00Z`, match: film(title), people: [{ id: 'p', displayName: 'Craig', lastSeen: on, cantMakeIt: false }, { ...MARK, lastSeen: on, cantMakeIt: false }] })
const opened = (list: HTMLElement) => within(list).getAllByRole('link').map((link) => link.getAttribute('href')?.slice(-2))

beforeEach(() => {
  mocks.fetchMovieNights.mockResolvedValue({ items: [], total: 0, people: [MARK, SAM] })
  mocks.fetchCinemaTrips.mockResolvedValue({ upcoming: [], past: [] })
  mocks.fetchCinemaFilms.mockResolvedValue({})
  mocks.createMovieNight.mockResolvedValue({ id: NEW_NIGHT })
  mocks.fetchWatchlists.mockResolvedValue({ items: [], total: 0, people: [MARK, SAM] })
})
afterEach(() => {
  cleanup()
  vi.restoreAllMocks()
  vi.resetAllMocks()
})

describe('MovieNightPage — what is coming up leads (AL5, #422)', () => {
  it('opens on the open nights, then watchlists, then past nights, with no cinema trip (AR1, #449)', async () => {
    vi.spyOn(Date, 'now').mockReturnValue(Date.parse('2026-11-05T12:00:00Z'))
    const { tripFixture } = await import('./cinema-trip-fixture')
    mocks.fetchMovieNights.mockResolvedValue({ items: [night(5, { plannedStart: '2026-11-05T20:00:00Z' }), over(1, 'The Exorcist', '2026-10-11')], total: 2, people: [MARK] })
    mocks.fetchCinemaTrips.mockResolvedValue({ upcoming: [tripFixture()], past: [tripFixture({ id: '00000000-0000-4000-8000-000000000777', status: 'cancelled', cancelledAtUtc: '2026-11-02T10:00:00Z' })] })
    renderPage()

    const coming = await screen.findByRole('list', { name: 'Coming up' })
    expect(within(coming).getAllByRole('link').map((link) => link.getAttribute('href'))).toEqual([`/movie-night/${night(5).id}`])
    expect(screen.getAllByRole('heading', { level: 2 }).map((heading) => heading.textContent)).toEqual(['Coming up', 'Watchlists', 'Past nights'])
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

  it('offers to plan a night and to make a watchlist with somebody (AU2, #475)', async () => {
    mocks.createWatchlist.mockResolvedValue({ id: 'w' })
    renderPage()
    expect((await screen.findByRole('button', { name: 'Plan a night' })).getAttribute('aria-expanded')).toBe('false')
    fireEvent.click(await screen.findByRole('button', { name: 'New watchlist' }))
    fireEvent.change(await screen.findByLabelText('Name'), { target: { value: ' Horrors ' } })
    expect((screen.getByRole('button', { name: 'Choose who’s on it' }) as HTMLButtonElement).disabled).toBe(true)
    fireEvent.click(screen.getByRole('checkbox', { name: 'Mark' }))
    fireEvent.click(screen.getByRole('button', { name: 'Make the watchlist' }))
    await waitFor(() => expect(mocks.createWatchlist).toHaveBeenCalledWith('Horrors', [MARK.id]))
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
    const past = (await screen.findByText('Past trips (1)')).closest('details')!
    expect(past.hasAttribute('open')).toBe(false)
    // In page order: the trips, the programme, the fold.
    const programme = screen.getByRole('region', { name: 'At the cinema' })
    expect(yours.compareDocumentPosition(programme) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy()
    expect(programme.compareDocumentPosition(past) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy()
    // The list is not on this view.
    expect(screen.queryByRole('heading', { name: 'The list' })).toBeNull()
  })

  it('draws no trips section on the cinema view with none (AR1, #449)', async () => {
    renderPage('/movie-night/cinema')
    expect(await screen.findByRole('region', { name: 'At the cinema' })).not.toBeNull()
    await waitFor(() => expect(mocks.fetchCinemaTrips).toHaveBeenCalled())
    expect(screen.queryByText(/Your trips|Past trips/)).toBeNull()
  })

  // #482: #481's rule on this view.
  it('draws no programme until the trips are in, then no past trips until the programme is', async () => {
    const { tripFixture } = await import('./cinema-trip-fixture')
    let trips!: (list: unknown) => void
    let programme!: (films: unknown) => void
    mocks.fetchCinemaTrips.mockReturnValue(new Promise((resolve) => { trips = resolve }))
    mocks.fetchCinemaFilms.mockReturnValue(new Promise((resolve) => { programme = resolve }))
    renderPage('/movie-night/cinema')
    expect(await screen.findByText('Getting your cinema trips')).not.toBeNull()
    expect(screen.queryByRole('region', { name: 'At the cinema' })).toBeNull()
    // Both are asked for at once: the second does not wait for the first.
    expect(mocks.fetchCinemaFilms).toHaveBeenCalledTimes(1)

    trips({ upcoming: [tripFixture()], past: [tripFixture({ id: '00000000-0000-4000-8000-000000000777', status: 'past' })] })
    expect(await screen.findByRole('list', { name: 'Your trips' })).not.toBeNull()
    expect(screen.getByRole('region', { name: 'At the cinema' })).not.toBeNull()
    expect(screen.queryByText('Getting your cinema trips')).toBeNull()
    expect(screen.queryByText('Past trips (1)')).toBeNull()

    programme({})
    expect(await screen.findByText('Past trips (1)')).not.toBeNull()
    expect(mocks.fetchCinemaFilms).toHaveBeenCalledTimes(1)
  })

  it('keeps the past trips when the programme could not be read', async () => {
    const { tripFixture } = await import('./cinema-trip-fixture')
    mocks.fetchCinemaTrips.mockResolvedValue({ upcoming: [], past: [tripFixture({ status: 'past' })] })
    mocks.fetchCinemaFilms.mockRejectedValue(new Error('The programme is down'))
    renderPage('/movie-night/cinema')
    expect(await screen.findByText('Past trips (1)')).not.toBeNull()
    expect(screen.getByRole('region', { name: 'At the cinema' })).not.toBeNull()
  })

  it('says when the nights could not be read, and tries again', async () => {
    mocks.fetchMovieNights.mockRejectedValueOnce(new Error('Nights are down'))
    renderPage()
    expect(await screen.findByText('Your movie nights could not be loaded')).not.toBeNull()
    // The watchlists still work with the nights unread.
    expect(await screen.findByRole('button', { name: 'New watchlist' })).not.toBeNull()
    fireEvent.click(screen.getByRole('button', { name: 'Try again' }))
    await waitFor(() => expect(screen.queryByText('Your movie nights could not be loaded')).toBeNull())
  })

  // #481: a part drawn before what is above it moves as that arrives, and a tap then misses it.
  it('draws nothing under the nights until they are in, then nothing under the watchlists until they are', async () => {
    vi.spyOn(Date, 'now').mockReturnValue(Date.parse('2026-11-05T12:00:00Z'))
    let nights!: (list: unknown) => void
    let lists!: (list: unknown) => void
    mocks.fetchMovieNights.mockReturnValue(new Promise((resolve) => { nights = resolve }))
    mocks.fetchWatchlists.mockReturnValue(new Promise((resolve) => { lists = resolve }))
    renderPage()
    expect(await screen.findByText('Getting your movie nights')).not.toBeNull()
    expect(screen.queryByRole('button')).toBeNull()
    // Both are asked for at once: the second does not wait for the first.
    expect(mocks.fetchWatchlists).toHaveBeenCalledTimes(1)

    nights({ items: [night(5, { plannedStart: '2026-11-05T20:00:00Z' }), over(1, 'The Exorcist', '2026-10-11')], total: 2, people: [MARK] })
    expect(await screen.findByRole('button', { name: 'Plan a night' })).not.toBeNull()
    expect(screen.getByRole('list', { name: 'Coming up' })).not.toBeNull()
    expect(screen.getByText('Getting your watchlists')).not.toBeNull()
    expect(screen.queryByRole('button', { name: 'New watchlist' })).toBeNull()
    expect(screen.queryByRole('list', { name: 'Past nights' })).toBeNull()

    lists({ items: [], total: 0, people: [MARK] })
    expect(await screen.findByRole('button', { name: 'New watchlist' })).not.toBeNull()
    expect(screen.getByRole('list', { name: 'Past nights' })).not.toBeNull()
    expect(screen.queryByText(/^Getting your/)).toBeNull()
    expect(mocks.fetchWatchlists).toHaveBeenCalledTimes(1)
  })

  it('keeps a form that is open while the nights are read again after a failure', async () => {
    mocks.fetchMovieNights.mockRejectedValueOnce(new Error('Nights are down')).mockReturnValueOnce(new Promise(() => undefined))
    renderPage()
    fireEvent.click(await screen.findByRole('button', { name: 'New watchlist' }))
    fireEvent.change(await screen.findByLabelText('Name'), { target: { value: 'Horrors' } })
    fireEvent.click(screen.getByRole('button', { name: 'Try again' }))
    await waitFor(() => expect((screen.getByRole('button', { name: 'Try again' }) as HTMLButtonElement).disabled).toBe(true))
    expect((screen.getByLabelText('Name') as HTMLInputElement).value).toBe('Horrors')
    expect(screen.getByText('Your movie nights could not be loaded')).not.toBeNull()
  })

  it('is two views, At home and At the cinema, with the one open marked', async () => {
    renderPage()
    const views = within(screen.getByRole('navigation', { name: 'Movie night views' }))
    expect(views.getByRole('link', { name: 'At home' }).getAttribute('aria-current')).toBe('page')
    expect(views.getByRole('link', { name: 'At the cinema' }).getAttribute('href')).toBe('/movie-night/cinema')
    expect(views.getByRole('link', { name: 'At the cinema' }).getAttribute('aria-current')).toBeNull()
  })
})

/** Unfold the form, and wait for who can be asked. */
const plan = async () => {
  fireEvent.click(await screen.findByRole('button', { name: 'Plan a night' }))
  await waitFor(() => expect(screen.queryByText('Finding who you can ask…')).toBeNull())
}

describe('MovieNightPage — planning one (AL5, #422; AT2, #474)', () => {
  it('asks who is in with nobody ticked, and the button says who it asks (AE10, A)', async () => {
    renderPage()
    await plan()
    const mark = await screen.findByRole('checkbox', { name: 'Mark' })
    expect((mark as HTMLInputElement).checked).toBe(false)
    expect((screen.getByRole('button', { name: 'Choose who’s in' }) as HTMLButtonElement).disabled).toBe(true)
    fireEvent.click(mark)
    fireEvent.click(screen.getByRole('checkbox', { name: 'Sam' }))
    fireEvent.click(screen.getByRole('button', { name: 'Start and ask Mark and Sam' }))

    await waitFor(() => expect(mocks.createMovieNight).toHaveBeenCalledWith(undefined, [MARK.id, SAM.id]))
    expect(await screen.findByText('The night')).not.toBeNull()
  })

  it('still starts one when there is nobody to ask', async () => {
    mocks.fetchMovieNights.mockResolvedValue({ items: [], total: 0, people: [] })
    renderPage()
    await plan()
    fireEvent.click(await screen.findByRole('button', { name: 'Start a movie night' }))
    await waitFor(() => expect(mocks.createMovieNight).toHaveBeenCalledWith(undefined, []))
  })

  it('is for tonight unless a date is picked, which is sent as a UTC instant', async () => {
    renderPage()
    await plan()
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
    await waitFor(() => expect(mocks.createMovieNight).toHaveBeenCalledWith(new Date('2036-07-10T20:30').toISOString(), [MARK.id]))
  })

  it('says why one could not be started, and keeps what was chosen', async () => {
    mocks.createMovieNight.mockRejectedValue(new Error('Pick a time that is still to come'))
    renderPage()
    await plan()
    fireEvent.click(await screen.findByRole('checkbox', { name: 'Mark' }))
    fireEvent.click(screen.getByRole('button', { name: 'Start and ask Mark' }))
    expect((await screen.findByRole('alert')).textContent).toBe('Pick a time that is still to come')
    expect((screen.getByRole('checkbox', { name: 'Mark' }) as HTMLInputElement).checked).toBe(true)
  })
})
