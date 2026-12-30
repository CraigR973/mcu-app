// @vitest-environment happy-dom
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { cleanup, fireEvent, render, screen } from '@testing-library/react'
import { MemoryRouter } from 'react-router'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { AddToMovieList } from './AddToMovieList'

const mocks = vi.hoisted(() => ({ addToMovieList: vi.fn(), fetchMovieNights: vi.fn(), fetchWatchlists: vi.fn() }))
vi.mock('@/lib/movie-night-api', () => mocks)
vi.mock('@/context/auth', () => ({ useAuth: () => ({ profile: { id: 'p' } }) }))

const answer = (alreadyThere: boolean) => ({ items: [], total: 0, addedId: null, alreadyThere })
const night = (id: string, plannedStart: string) => ({
  id, status: 'open', plannedStart, createdAt: plannedStart, settled: null, match: null,
  people: [{ id: 'p', displayName: 'Craig', cantMakeIt: false }, { id: 'm', displayName: 'Mark', cantMakeIt: false }],
})

function renderButtons() {
  const client = new QueryClient({ defaultOptions: { mutations: { retry: false } } })
  render(<QueryClientProvider client={client}><MemoryRouter><AddToMovieList film={{ movieId: 'heat' }} /></MemoryRouter></QueryClientProvider>)
}

const toNight = () => fireEvent.click(screen.getByRole('button', { name: 'Add to movie night' }))

beforeEach(() => {
  for (const call of Object.values(mocks)) call.mockReset()
  vi.spyOn(Date, 'now').mockReturnValue(Date.parse('2026-11-05T12:00:00Z'))
})
afterEach(() => { cleanup(); vi.restoreAllMocks() })

describe('AddToMovieList (AU2, #475)', () => {
  it('adds straight to the one night coming, names it and stays', async () => {
    mocks.fetchMovieNights.mockResolvedValue({ items: [night('a', '2026-11-07T20:00:00Z')] })
    mocks.addToMovieList.mockResolvedValue(answer(false))
    renderButtons()
    toNight()
    expect(await screen.findByText('Added to the movie night: Sat 7 Nov with Mark.')).not.toBeNull()
    expect(mocks.addToMovieList).toHaveBeenCalledWith({ nightId: 'a' }, { movieId: 'heat' })
    expect(screen.getByRole('link', { name: 'See that night' }).getAttribute('href')).toBe('/movie-night/a')
  })

  it('asks which night when several are coming', async () => {
    mocks.fetchMovieNights.mockResolvedValue({ items: [night('a', '2026-11-07T20:00:00Z'), night('b', '2026-11-13T20:00:00Z')] })
    mocks.addToMovieList.mockResolvedValue(answer(true))
    renderButtons()
    toNight()
    fireEvent.click(await screen.findByRole('button', { name: 'Fri 13 Nov with Mark' }))
    expect(await screen.findByText('It was already on the movie night: Fri 13 Nov with Mark. It has your upvote.')).not.toBeNull()
    expect(mocks.addToMovieList).toHaveBeenCalledWith({ nightId: 'b' }, { movieId: 'heat' })
  })

  it('says when no night is coming, and offers a watchlist by name', async () => {
    mocks.fetchMovieNights.mockResolvedValue({ items: [] })
    mocks.fetchWatchlists.mockResolvedValue({ items: [{ id: 'w', name: 'Horrors' }] })
    mocks.addToMovieList.mockRejectedValue(new Error('No such film'))
    renderButtons()
    toNight()
    expect(await screen.findByText('No movie night is coming up.')).not.toBeNull()
    fireEvent.click(screen.getByRole('button', { name: 'Add to a watchlist' }))
    fireEvent.click(await screen.findByRole('button', { name: 'Horrors' }))
    expect((await screen.findByRole('alert')).textContent).toBe('No such film')
  })
})
