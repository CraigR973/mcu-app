// @vitest-environment happy-dom
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { cleanup, fireEvent, render, screen } from '@testing-library/react'
import { MemoryRouter, Route, Routes } from 'react-router'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { AddToMovieList } from './AddToMovieList'

const mocks = vi.hoisted(() => ({ addToMovieList: vi.fn() }))
vi.mock('@/lib/movie-night-api', () => mocks)

const answer = (alreadyThere: boolean) => ({ items: [], total: 0, addedId: null, alreadyThere })

function renderButton() {
  const client = new QueryClient({ defaultOptions: { mutations: { retry: false } } })
  render(
    <QueryClientProvider client={client}>
      <MemoryRouter>
        <Routes>
          <Route path="/" element={<><h1>The film</h1><AddToMovieList film={{ movieId: 'heat' }} /></>} />
          <Route path="/movie-night" element={<p>The list page</p>} />
        </Routes>
      </MemoryRouter>
    </QueryClientProvider>,
  )
}

const add = () => fireEvent.click(screen.getByRole('button', { name: 'Add to the list' }))

beforeEach(() => mocks.addToMovieList.mockReset())
afterEach(cleanup)

describe('AddToMovieList (AT2, #474)', () => {
  it('adds the film and stays on its page, with a link to the list', async () => {
    mocks.addToMovieList.mockResolvedValue(answer(false))
    renderButton()
    add()
    expect(await screen.findByText('Added to the movie list.')).not.toBeNull()
    expect(mocks.addToMovieList).toHaveBeenCalledWith({ movieId: 'heat' })
    expect(screen.getByRole('heading', { name: 'The film' })).not.toBeNull()
    fireEvent.click(screen.getByRole('link', { name: 'View the list' }))
    expect(screen.getByText('The list page')).not.toBeNull()
  })

  it('says when it was there already, and why when it could not be added', async () => {
    mocks.addToMovieList.mockResolvedValueOnce(answer(true)).mockRejectedValueOnce(new Error('No such film'))
    renderButton()
    add()
    expect(await screen.findByText('It was already on the movie list. It has your upvote.')).not.toBeNull()
    add()
    expect((await screen.findByRole('alert')).textContent).toBe('No such film')
  })
})
