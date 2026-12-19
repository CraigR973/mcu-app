// @vitest-environment happy-dom
import { focusManager, QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { act, cleanup, renderHook, waitFor } from '@testing-library/react'
import type { ReactNode } from 'react'
import { afterEach, beforeEach, expect, it, vi } from 'vitest'

const api = vi.hoisted(() => ({ fetchMovieNight: vi.fn(), fetchMovieNightCandidates: vi.fn(), streamMovieNightEvents: vi.fn() }))
vi.mock('./movie-night-api', () => api)

import { useNight } from './night-live'

const NIGHT = { id: 'n', status: 'open', people: [], match: null }
const LIST = { items: [], total: 0, addedId: null }

async function* quiet() {
  await new Promise(() => undefined)
  yield* []
}

function setup(client = new QueryClient({ defaultOptions: { queries: { retry: false, staleTime: 300_000 } } })) {
  const wrapper = ({ children }: { children: ReactNode }) => <QueryClientProvider client={client}>{children}</QueryClientProvider>
  return { client, ...renderHook(() => useNight('n'), { wrapper }) }
}

beforeEach(() => {
  api.fetchMovieNight.mockReset().mockResolvedValue(NIGHT)
  api.fetchMovieNightCandidates.mockReset().mockResolvedValue(LIST)
  api.streamMovieNightEvents.mockReset().mockImplementation(() => quiet())
})
afterEach(() => {
  cleanup()
  focusManager.setFocused(undefined)
  vi.useRealTimers()
})

it('shows the night already on the phone, and reads it again as it opens however recently it was read', async () => {
  const { client, unmount } = setup()
  await waitFor(() => expect(client.getQueryData(['movie-night', 'n'])).toEqual(NIGHT))
  unmount()

  // Mark makes the match while Craig is on another page, and Craig comes back on the push.
  api.fetchMovieNight.mockResolvedValue({ ...NIGHT, match: { title: 'Heat' } })
  const { result } = setup(client)
  expect(result.current.session.data).toEqual(NIGHT)
  await waitFor(() => expect(result.current.session.data?.match).toEqual({ title: 'Heat' }))
  expect(api.fetchMovieNightCandidates).toHaveBeenCalledTimes(2)
})

it('reads the night and its films again when it comes back into view', async () => {
  setup()
  await waitFor(() => expect(api.fetchMovieNightCandidates).toHaveBeenCalledTimes(1))
  act(() => focusManager.setFocused(false))
  act(() => focusManager.setFocused(true))
  await waitFor(() => expect(api.fetchMovieNight).toHaveBeenCalledTimes(2))
  expect(api.fetchMovieNightCandidates).toHaveBeenCalledTimes(2)
})

it('opens a dropped stream again, waiting longer each time nothing is heard, and reads what was missed', async () => {
  vi.useFakeTimers()
  api.streamMovieNightEvents.mockImplementation(async function* () {
    yield* []
    throw new TypeError('Load failed')
  })
  const { result, unmount } = setup()
  await act(async () => { await vi.advanceTimersByTimeAsync(100) })
  expect(result.current.outOfTouch).toBe(true)
  expect(api.streamMovieNightEvents).toHaveBeenCalledTimes(1)
  expect(api.fetchMovieNight).toHaveBeenCalledTimes(1)

  await act(async () => { await vi.advanceTimersByTimeAsync(2_000) })
  expect(api.streamMovieNightEvents).toHaveBeenCalledTimes(2)
  expect(api.fetchMovieNight).toHaveBeenCalledTimes(2)
  expect(api.fetchMovieNightCandidates).toHaveBeenCalledTimes(2)
  await act(async () => { await vi.advanceTimersByTimeAsync(2_000) })
  expect(api.streamMovieNightEvents).toHaveBeenCalledTimes(2)

  // This time it stays open, and the first thing heard says it is back.
  api.streamMovieNightEvents.mockImplementation(async function* () {
    yield { kind: 'vote', sessionId: 'n' }
    yield* quiet()
  })
  await act(async () => { await vi.advanceTimersByTimeAsync(2_000) })
  expect(api.streamMovieNightEvents).toHaveBeenCalledTimes(3)
  expect(result.current.outOfTouch).toBe(false)

  unmount()
  await vi.advanceTimersByTimeAsync(120_000)
  expect(api.streamMovieNightEvents).toHaveBeenCalledTimes(3)
})

it('keeps the list it has, and says so, when reading it again fails', async () => {
  const { client, result } = setup()
  await waitFor(() => expect(result.current.films.data).toEqual(LIST))
  expect(result.current.outOfTouch).toBe(false)
  api.fetchMovieNightCandidates.mockRejectedValue(new Error('Bad gateway'))
  await act(async () => { await client.invalidateQueries({ queryKey: ['movie-night-candidates', 'n'] }) })
  await waitFor(() => expect(result.current.outOfTouch).toBe(true))
  expect(result.current.films.data).toEqual(LIST)
})

it('has Home read again once the page is left: the invitation has been opened (AL3, #422)', async () => {
  const { client, unmount } = setup()
  client.setQueryData(['needs-you', 'mark'], { items: [] })
  await waitFor(() => expect(client.getQueryData(['movie-night', 'n'])).toEqual(NIGHT))
  expect(client.getQueryState(['needs-you', 'mark'])?.isInvalidated).toBe(false)
  unmount()
  expect(client.getQueryState(['needs-you', 'mark'])?.isInvalidated).toBe(true)
})
