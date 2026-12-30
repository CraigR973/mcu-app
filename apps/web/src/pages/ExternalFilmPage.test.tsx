// @vitest-environment happy-dom
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { cleanup, fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import { MemoryRouter, Route, Routes, useLocation } from 'react-router'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

const mocks = vi.hoisted(() => ({
  fetchExternalFilm: vi.fn(),
  fetchMovieNights: vi.fn(),
  addWanted: vi.fn(),
  createMovieNight: vi.fn(),
  suggestMovieNightFilm: vi.fn(),
}))
vi.mock('@/lib/movie-night-api', () => mocks)
vi.mock('@/lib/api', async (importOriginal) => ({
  ...(await importOriginal<typeof import('@/lib/api')>()),
  ...mocks,
}))

// Rendered as the app renders it, inside a signed-in session: full access unless a case says
// otherwise (AJ1, #411).
const auth = vi.hoisted(() => ({ role: 'viewer' as 'admin' | 'viewer' | 'member' }))
vi.mock('@/context/auth', () => ({
  useAuth: () => ({
    profile: { id: '3f2504e0-4f89-41d3-9a0c-0305e82c3001', displayName: 'Mark', role: auth.role, hasPin: true, onboardingCompleted: true },
  }),
}))

import ExternalFilmPage from './ExternalFilmPage'

const FILM = {
  tmdbId: 11050, title: 'The Card Player', year: 2004, posterPath: null, backdropPath: null,
  overview: 'A film nobody here owns.', runtimeMinutes: 103, genres: ['Thriller'],
  cast: ['Top Billed'], directors: ['Dario Argento'], movieId: null, owned: false,
  wanted: false, region: 'GB', link: 'https://www.themoviedb.org/movie/11050/watch?locale=GB',
  offers: [
    { providerId: 8, providerName: 'Netflix', logoPath: null, kind: 'flatrate' },
    { providerId: 2, providerName: 'Apple TV', logoPath: null, kind: 'rent' },
  ],
}

const NIGHT = {
  id: '3f2504e0-4f89-41d3-9a0c-0305e82c3401', status: 'open', filters: {}, people: [],
  inviteToken: 'token', invitePath: '/movie-night/join/token', participantCount: 2,
  createdAt: '2026-09-23T18:00:00Z', endedAt: null,
}

function Where() {
  return <output aria-label="Current page">{useLocation().pathname}</output>
}

function renderCard(state?: unknown) {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false }, mutations: { retry: false } } })
  render(
    <QueryClientProvider client={client}>
      <MemoryRouter initialEntries={[{ pathname: '/films/tmdb/11050', state }]}>
        <Routes>
          <Route path="/films/tmdb/:tmdbId" element={<ExternalFilmPage />} />
          <Route path="*" element={null} />
        </Routes>
        <Where />
      </MemoryRouter>
    </QueryClientProvider>,
  )
}

beforeEach(() => {
  mocks.fetchExternalFilm.mockReset().mockResolvedValue(FILM)
  mocks.fetchMovieNights.mockReset().mockResolvedValue({ items: [], total: 0 })
  mocks.addWanted.mockReset().mockResolvedValue({})
  mocks.suggestMovieNightFilm.mockReset().mockResolvedValue({ items: [], total: 0 })
})

afterEach(() => {
  cleanup()
  auth.role = 'viewer'
})

describe('ExternalFilmPage', () => {
  it('describes a film nobody here owns, and where to watch it', async () => {
    renderCard()

    expect(await screen.findByRole('heading', { name: 'The Card Player' })).not.toBeNull()
    expect(screen.getByText('Netflix')).not.toBeNull()
    expect(screen.getByText('Apple TV')).not.toBeNull()
    expect(screen.getByRole('link', { name: /Prices and links on TMDB/ }).getAttribute('href')).toBe(FILM.link)
    expect(mocks.fetchExternalFilm).toHaveBeenCalledWith(11050)
  })

  it('offers a member no Add to Wanted, since wants are full access (AJ1)', async () => {
    auth.role = 'member'
    renderCard()
    expect(await screen.findByRole('heading', { name: 'The Card Player' })).not.toBeNull()
    expect(screen.queryByRole('button', { name: /Add to Wanted/ })).toBeNull()
  })

  it('adds it to Wanted by its TMDB id', async () => {
    renderCard()
    fireEvent.click(await screen.findByRole('button', { name: /Add to Wanted/ }))

    await waitFor(() => expect(mocks.addWanted).toHaveBeenCalledWith({ tmdbId: 11050 }))
  })

  it('offers it to an open movie night, says so and stays (AT1, #474)', async () => {
    mocks.fetchMovieNights.mockResolvedValue({ items: [NIGHT], total: 1 })
    renderCard()
    fireEvent.click(await screen.findByRole('button', { name: /Add to movie night/ }))

    await waitFor(() =>
      expect(mocks.suggestMovieNightFilm).toHaveBeenCalledWith(NIGHT.id, {
        tmdbId: 11050, title: 'The Card Player', year: 2004, posterPath: null,
      }),
    )
    expect((await screen.findByRole('link', { name: 'View the night' })).getAttribute('href')).toBe(`/movie-night/${NIGHT.id}`)
  })

  it('offers to start one with it when none is open (AL5, #422)', async () => {
    mocks.fetchMovieNights.mockResolvedValue({ items: [], total: 0, people: [] })
    mocks.createMovieNight.mockResolvedValue(NIGHT)
    renderCard()
    fireEvent.click(await screen.findByRole('button', { name: 'Start a movie night' }))
    expect(screen.queryByRole('button', { name: /Add to movie night/ })).toBeNull()

    // Nobody here owns it, so it takes with it what there is to show.
    const sheet = within(await screen.findByRole('dialog', { name: 'Start a movie night' }))
    fireEvent.click(await sheet.findByRole('button', { name: 'Start a movie night' }))
    await waitFor(() => expect(mocks.createMovieNight).toHaveBeenCalledWith({}, undefined, [], { tmdbId: 11050, title: 'The Card Player', year: 2004, posterPath: null }))
    expect((await screen.findByRole('link', { name: 'View the night' })).getAttribute('href')).toBe(`/movie-night/${NIGHT.id}`)
    expect(screen.getByLabelText('Current page').textContent).toBe('/films/tmdb/11050')
  })

  it('sends an owned film to its own page instead', async () => {
    mocks.fetchExternalFilm.mockResolvedValue({ ...FILM, owned: true, movieId: '11111111-1111-4111-8111-111111111111' })
    renderCard()

    await waitFor(() =>
      expect(screen.getByLabelText('Current page').textContent).toBe('/movies/11111111-1111-4111-8111-111111111111'),
    )
  })

  it('points at the shelf copy it might be', async () => {
    renderCard({ maybeOwned: { movieId: '44444444-4444-4444-8444-444444444444', title: 'Card Player, The' } })

    expect(await screen.findByText(/might be your copy of “Card Player, The”/)).not.toBeNull()
    expect(screen.getByRole('link', { name: 'Open it' }).getAttribute('href')).toBe('/movies/44444444-4444-4444-8444-444444444444')
  })
})
