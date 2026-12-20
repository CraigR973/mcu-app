import { QueryClient, QueryObserver } from '@tanstack/react-query'
import { afterEach, describe, expect, it, vi } from 'vitest'

const api = vi.hoisted(() => ({ fetchMovieNights: vi.fn() }))
vi.mock('./movie-night-api', () => api)

import { nightForFilm, putNight, takesFilms, withNewNight } from './movie-nights'

const YOU = 'craig'
const night = (id: string, status = 'open', changes: object = {}) => ({ id, status, createdAt: '2026-11-13T20:00:00Z', plannedStart: null, people: [{ id: YOU }, { id: 'mark' }], ...changes }) as never

afterEach(() => vi.clearAllMocks())

describe('nightForFilm — the night a film page adds to', () => {
  it('keeps the night the person picked, asking nothing', async () => {
    expect(await nightForFilm(new QueryClient(), 'picked', YOU)).toBe('picked')
    expect(api.fetchMovieNights).not.toHaveBeenCalled()
  })

  it('reads the newest open night as it is now, not the list already on the phone', async () => {
    const client = new QueryClient()
    // The list read before the night was started: only an older night is open.
    client.setQueryData(['movie-nights'], { items: [night('older')], people: [] })
    api.fetchMovieNights.mockResolvedValue({ items: [night('just-started'), night('older'), night('done', 'ended')], people: [] })
    expect(await nightForFilm(client, '', YOU)).toBe('just-started')
    expect(api.fetchMovieNights).toHaveBeenCalledTimes(1)
  })

  it('says so when no night is open', async () => {
    api.fetchMovieNights.mockResolvedValue({ items: [night('done', 'ended')], people: [] })
    await expect(nightForFilm(new QueryClient(), '', YOU)).rejects.toThrow('There is no open movie night to add it to.')
  })
})

describe('a night that still takes films (AL4, #422)', () => {
  it('is open, its film not settled, and one you can make', () => {
    expect(takesFilms(night('n'), YOU)).toBe(true)
    expect(takesFilms(night('n', 'ended'), YOU)).toBe(false)
    expect(takesFilms(night('n', 'open', { settled: { film: {} } }), YOU)).toBe(false)
    const out = night('n', 'open', { people: [{ id: YOU, cantMakeIt: true }, { id: 'mark' }] })
    expect(takesFilms(out, YOU)).toBe(false)
    // Their night is not closed to everybody else.
    expect(takesFilms(out, 'mark')).toBe(true)
  })

  it('is the one a film page adds to, past a newer one that does not', async () => {
    api.fetchMovieNights.mockResolvedValue({ items: [night('settled', 'open', { settled: { film: {} } }), night('older')], people: [] })
    expect(await nightForFilm(new QueryClient(), '', YOU)).toBe('older')
  })
})

describe('putNight — the whole night as a change left it (AL4, #422)', () => {
  const KEY = ['movie-night', 'n']

  it('takes the place of the one on the phone, asking nothing', async () => {
    const client = new QueryClient()
    client.setQueryData(KEY, night('n', 'ended'))
    await putNight(client, night('n'))
    expect(client.getQueryData(KEY)).toMatchObject({ status: 'open' })
    expect(client.getQueryState(KEY)?.isInvalidated).toBe(false)
  })

  it('is not undone by a read that was already on its way, and reads again', async () => {
    const client = new QueryClient()
    let late!: (value: unknown) => void
    const reads = vi.fn()
      .mockImplementationOnce(() => new Promise((resolve) => { late = resolve }))
      .mockResolvedValue(night('n', 'open', { startedById: 'read-again' }))
    const observer = new QueryObserver(client, { queryKey: KEY, queryFn: reads })
    const stop = observer.subscribe(() => undefined)
    await putNight(client, night('n', 'open', { startedById: 'changed' }))
    late(night('n', 'open', { startedById: 'from-before' }))
    await vi.waitFor(() => expect(client.getQueryData(KEY)).toMatchObject({ startedById: 'read-again' }))
    expect(reads).toHaveBeenCalledTimes(2)
    stop()
  })
})

describe('withNewNight — a night just started', () => {
  it('goes at the top of the list on the phone, once', () => {
    const started = night('new')
    expect(withNewNight({ items: [night('older'), started], people: [] } as never, started)?.items.map((item) => item.id)).toEqual(['new', 'older'])
    expect(withNewNight(undefined, started)).toBeUndefined()
  })
})
