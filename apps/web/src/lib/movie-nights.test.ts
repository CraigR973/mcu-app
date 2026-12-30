import { QueryClient, QueryObserver } from '@tanstack/react-query'
import { afterEach, describe, expect, it, vi } from 'vitest'

import { putList, putNight, withNewNight } from './movie-nights'

const night = (id: string, status = 'open', changes: object = {}) => ({ id, status, createdAt: '2026-11-13T20:00:00Z', plannedStart: null, people: [{ id: 'craig' }, { id: 'mark' }], ...changes }) as never

afterEach(() => vi.clearAllMocks())

describe('putList — a list as a write left it (AU2, #475)', () => {
  it('is shown at once under that list’s own key, and the ideas and watchlists are read again', () => {
    const client = new QueryClient()
    client.setQueryData(['movie-list', 'night:one'], { items: [] })
    client.setQueryData(['movie-list', 'watchlist:two'], { items: [] })
    client.setQueryData(['movie-list-ideas', 'night:one'], { items: [] })
    client.setQueryData(['watchlists'], { items: [] })
    putList(client, { nightId: 'one' }, { items: [], total: 1 } as never)
    expect(client.getQueryData(['movie-list', 'night:one'])).toMatchObject({ total: 1 })
    expect(client.getQueryState(['movie-list', 'watchlist:two'])?.isInvalidated).toBe(false)
    expect(client.getQueryState(['movie-list-ideas', 'night:one'])?.isInvalidated).toBe(true)
    expect(client.getQueryState(['watchlists'])?.isInvalidated).toBe(true)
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
