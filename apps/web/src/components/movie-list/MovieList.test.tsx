// @vitest-environment happy-dom
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { act, cleanup, fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import { MemoryRouter } from 'react-router'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { MovieList } from './MovieList'

const mocks = vi.hoisted(() => ({ fetchWatchlists: vi.fn(), removeListFilm: vi.fn(),
  addToMovieList: vi.fn(),
  fetchMovieIdeas: vi.fn(),
  fetchMovieList: vi.fn(),
  fetchSearch: vi.fn(),
  fetchSearchBeyond: vi.fn(),
  upvoteListFilm: vi.fn(),
}))
vi.mock('@/lib/movie-night-api', () => mocks)
vi.mock('@/lib/api-core', async (original) => ({
  ...(await original<typeof import('@/lib/api-core')>()),
  fetchSearch: mocks.fetchSearch,
  fetchSearchBeyond: mocks.fetchSearchBeyond,
  posterUrl: (path: string | null) => path ?? '/placeholder-poster.svg',
}))

const MARK = { id: '22222222-2222-4222-8222-222222222222', displayName: 'Mark' }
const ME = { id: '11111111-1111-4111-8111-111111111111', displayName: 'Craig' }
const HEAT = {
  id: 'heat', movieId: 'heat-page', tmdbId: 949, title: 'Heat', year: 1995, posterPath: null, runtimeMinutes: 170,
  places: [{ location: 'Lounge', section: 'Lounge', shelf: 'Left' }], owned: true, upvotes: [ME, MARK], mine: true, goingUpvotes: null,
}
const RENTED = { ...HEAT, id: 'rented', movieId: null, title: 'Rooftop Opera', places: [], owned: false, upvotes: [MARK], mine: false }
const list = (items = [HEAT, RENTED], extra: object = {}) => ({ items, total: items.length, addedId: null, alreadyThere: false, ...extra })

function renderList() {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false }, mutations: { retry: false } } })
  render(<QueryClientProvider client={client}><MemoryRouter><MovieList on={{ nightId: 'night' }} /></MemoryRouter></QueryClientProvider>)
}

const rows = async () => within(await screen.findByRole('list', { name: 'The list' })).getAllByRole('listitem')

async function search(value: string) {
  const button = screen.queryByRole('button', { name: 'Add a film' })
  if (button) fireEvent.click(button)
  fireEvent.change(screen.getByRole('combobox', { name: 'Search for a film to add' }), { target: { value } })
  await act(async () => { await new Promise((resolve) => setTimeout(resolve, 300)) })
}

beforeEach(() => {
  for (const call of Object.values(mocks)) call.mockReset()
  mocks.fetchWatchlists.mockResolvedValue({ items: [], total: 0, people: [] })
  mocks.fetchMovieList.mockResolvedValue(list())
  mocks.fetchSearch.mockResolvedValue({ items: [], total: 0 })
  mocks.fetchSearchBeyond.mockResolvedValue({ query: '', items: [], unavailable: false })
})
afterEach(cleanup)

describe('MovieList — a night’s list and a watchlist’s (AU2, #475)', () => {
  it('shows each film with where it is and who has upvoted it, in the order sent', async () => {
    renderList()
    const [heat, rented] = await rows()
    expect(heat.textContent).toContain('1995 · 2h 50m')
    expect(heat.textContent).toContain('Lounge')
    expect(heat.textContent).toContain('Upvoted by you and Mark')
    expect(rented.textContent).toContain('Not on the shelf')
    expect(rented.textContent).toContain('Upvoted by Mark')
    expect(screen.queryByRole('button', { name: /Watch this/ })).toBeNull()
  })

  it('upvotes with one tap and takes it back with another, the count moving at once', async () => {
    let answer!: (value: unknown) => void
    mocks.upvoteListFilm.mockReturnValue(new Promise((resolve) => { answer = resolve }))
    renderList()
    fireEvent.click(await screen.findByRole('button', { name: 'Upvote Rooftop Opera, 1 so far' }))
    const tapped = await screen.findByRole('button', { name: 'Upvote Rooftop Opera, 2 so far' })
    expect(tapped.getAttribute('aria-pressed')).toBe('true')
    expect(mocks.upvoteListFilm).toHaveBeenCalledWith('rented', true)
    answer(list([HEAT, { ...RENTED, upvotes: [ME, MARK], mine: true }]))
    await waitFor(() => expect((tapped as HTMLButtonElement).disabled).toBe(false))

    fireEvent.click(screen.getByRole('button', { name: 'Upvote Heat, 2 so far' }))
    await waitFor(() => expect(mocks.upvoteListFilm).toHaveBeenCalledWith('heat', false))
  })

  it('adds any film found by searching, shelf or not, and says so', async () => {
    mocks.fetchSearchBeyond.mockResolvedValue({
      query: 'wave', unavailable: false,
      items: [{ tmdbId: 10001, title: 'Heat Wave', year: 1990, posterPath: '/wave.jpg', overview: '', movieId: null, lastWatchedAt: null, streamingOn: [], streamingChecked: true, maybeOwned: null }],
    })
    mocks.addToMovieList.mockResolvedValue(list())
    renderList()
    await search('wave')
    fireEvent.click(await screen.findByRole('option', { name: /Heat Wave/ }))

    await waitFor(() => expect(mocks.addToMovieList).toHaveBeenCalledWith({ nightId: 'night' }, { tmdbId: 10001, title: 'Heat Wave', year: 1990, posterPath: '/wave.jpg' }))
    expect(await screen.findByText('Heat Wave is on the list.')).not.toBeNull()
  })

  it('says when the film was already there, and why when one could not be added', async () => {
    mocks.fetchSearch.mockResolvedValue({ items: [{ id: 'heat-page', title: 'Heat', year: 1995, posterPath: null, runtimeMinutes: 170, lastWatchedAt: null, locations: [], bestFormatOwned: null, copyCount: 1 }], total: 1 })
    mocks.addToMovieList.mockResolvedValueOnce(list([HEAT], { alreadyThere: true })).mockRejectedValueOnce(new Error('No such film'))
    renderList()
    await search('heat')
    fireEvent.click(await screen.findByRole('option', { name: /Heat/ }))
    expect(await screen.findByText('Heat was already on the list. It has your upvote.')).not.toBeNull()
    expect(mocks.addToMovieList).toHaveBeenCalledWith({ nightId: 'night' }, { movieId: 'heat-page' })

    await search('heat')
    fireEvent.click(await screen.findByRole('option', { name: /Heat/ }))
    expect((await screen.findByRole('alert')).textContent).toBe('No such film')
  })

  it('keeps ideas folded until asked for, and one joins the list only when added', async () => {
    mocks.fetchMovieIdeas.mockResolvedValue({ items: [{ movieId: 'ronin', tmdbId: 8195, title: 'Ronin', year: 1998, posterPath: null, reason: 'inNeitherDiary' }], total: 1 })
    mocks.addToMovieList.mockResolvedValue(list())
    renderList()
    await rows()
    expect(mocks.fetchMovieIdeas).not.toHaveBeenCalled()
    fireEvent.click(screen.getByRole('button', { name: 'Stuck for ideas?' }))
    fireEvent.click(await screen.findByRole('button', { name: 'Add film Ronin' }))
    await waitFor(() => expect(mocks.addToMovieList).toHaveBeenCalledWith({ nightId: 'night' }, { movieId: 'ronin' }))
  })

  it('says when the list could not be read, and tries again', async () => {
    mocks.fetchMovieList.mockRejectedValueOnce(new Error('The list is down'))
    renderList()
    fireEvent.click(await screen.findByRole('button', { name: 'Try again' }))
    expect(await rows()).toHaveLength(2)
  })
})

describe('MovieList — watchlists (AU2, #475)', () => {
  const FRIDAY = { id: 'w', name: 'Friday horrors', people: [ME, MARK], films: 2, canManage: true }

  it('opens a watchlist under a night’s list and adds a film from it, marking what is there', async () => {
    mocks.fetchWatchlists.mockResolvedValue({ items: [FRIDAY], total: 1, people: [MARK] })
    mocks.fetchMovieList.mockImplementation((on: { nightId?: string }) => Promise.resolve(on.nightId ? list([HEAT]) : list([HEAT, { ...RENTED, tmdbId: 4242 }])))
    mocks.addToMovieList.mockResolvedValue(list())
    renderList()
    fireEvent.click(await screen.findByRole('button', { name: 'From Friday horrors' }))
    const films = within(await screen.findByRole('list', { name: 'Films on Friday horrors' }))
    expect(films.getByText('Added')).not.toBeNull()
    fireEvent.click(films.getByRole('button', { name: 'Add film Rooftop Opera' }))
    await waitFor(() => expect(mocks.addToMovieList).toHaveBeenCalled())
    expect(mocks.addToMovieList.mock.calls[0][0]).toEqual({ nightId: 'night' })
  })

  it('takes a film off a watchlist only after asking', async () => {
    mocks.removeListFilm.mockResolvedValue(list([HEAT]))
    const client = new QueryClient({ defaultOptions: { queries: { retry: false }, mutations: { retry: false } } })
    render(<QueryClientProvider client={client}><MemoryRouter><MovieList on={{ watchlistId: 'w' }} /></MemoryRouter></QueryClientProvider>)
    fireEvent.click(await screen.findByRole('button', { name: 'Remove Rooftop Opera' }))
    expect(mocks.removeListFilm).not.toHaveBeenCalled()
    fireEvent.click(screen.getByRole('button', { name: 'Remove for everyone' }))
    await waitFor(() => expect(mocks.removeListFilm).toHaveBeenCalledWith('rented'))
  })

  it('takes a copied film nobody has upvoted off a night, and no other (AV2, #479)', async () => {
    mocks.fetchMovieList.mockResolvedValue(list([HEAT, { ...RENTED, upvotes: [] }]))
    mocks.removeListFilm.mockResolvedValue(list([HEAT]))
    renderList()
    const [heat, rented] = await rows()
    expect(within(heat).queryByRole('button', { name: /Remove/ })).toBeNull()
    fireEvent.click(within(rented).getByRole('button', { name: 'Remove Rooftop Opera' }))
    expect(mocks.removeListFilm).not.toHaveBeenCalled()
    fireEvent.click(within(rented).getByRole('button', { name: 'Remove for everyone' }))
    await waitFor(() => expect(mocks.removeListFilm).toHaveBeenCalledWith('rented'))
    await waitFor(() => expect(screen.queryByText('Rooftop Opera')).toBeNull())
  })
})
