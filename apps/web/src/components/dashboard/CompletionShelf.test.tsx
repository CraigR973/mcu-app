// @vitest-environment happy-dom
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { cleanup, fireEvent, render, screen, within } from '@testing-library/react'
import { MemoryRouter } from 'react-router'
import { afterEach, describe, expect, it, vi } from 'vitest'

import type { CompletionSet } from '@mcu/shared'

const auth = vi.hoisted(() => ({ role: 'admin' as 'admin' | 'viewer' }))
const api = vi.hoisted(() => ({ fetchCompletionInsights: vi.fn(), excludeCompletionFilm: vi.fn(), addWanted: vi.fn() }))

vi.mock('@/context/auth', () => ({
  useAuth: () => ({ profile: { id: 'p1', displayName: 'Craig', role: auth.role } }),
}))
vi.mock('@/lib/api', async (importOriginal) => ({
  ...(await importOriginal<typeof import('@/lib/api')>()),
  ...api,
}))

import { CompletionShelf } from './CompletionShelf'

const film = (tmdbId: number, title: string, year: number, wanted = false) => ({ tmdbId, title, year, posterPath: null, owned: false, movieId: null, wanted, counts: true })

function set(id: string, name: string, owned: number, total: number, missingFilms: CompletionSet['missingFilms'], setType: CompletionSet['setType'] = 'director'): CompletionSet {
  return {
    id,
    setType,
    setKey: name,
    setName: name,
    ownedCount: owned,
    totalCount: total,
    missingCount: total - owned,
    percentComplete: Math.floor((owned * 100) / total),
    lastRefreshed: null,
    personProfilePath: null,
    excludedCount: 0,
    missingFilms,
  }
}

// Live data on 24 Dec: Eastwood 39 of 40, Kubrick 12 of 13, Hitchcock 48 of 54, the best actor
// set Tom Cruise 30 of 55, and David Lean complete at 15 of 15.
const EASTWOOD = set('3f2504e0-4f89-41d3-9a0c-0305e82c3701', 'Clint Eastwood', 39, 40, [film(54321, 'Piano Blues', 2003)])
const KUBRICK = set('3f2504e0-4f89-41d3-9a0c-0305e82c3702', 'Stanley Kubrick', 12, 13, [film(12345, 'Fear and Desire', 1953, true)])
const HITCHCOCK = set('3f2504e0-4f89-41d3-9a0c-0305e82c3703', 'Alfred Hitchcock', 48, 54, [
  film(2753, 'The Mountain Eagle', 1926),
  film(2754, 'The Pleasure Garden', 1925),
  film(2755, 'Downhill', 1927),
])
const CRUISE = set('3f2504e0-4f89-41d3-9a0c-0305e82c3704', 'Tom Cruise', 30, 55, [film(9001, 'Endless Love', 1981), film(9002, 'Losin’ It', 1983), film(9003, 'All the Right Moves', 1983)], 'actor')
const LEAN = set('3f2504e0-4f89-41d3-9a0c-0305e82c3705', 'David Lean', 15, 15, [])
const WILDER = set('3f2504e0-4f89-41d3-9a0c-0305e82c3706', 'Billy Wilder', 24, 26, [film(7001, 'Mauvaise Graine', 1934), film(7002, 'The Spirit of St. Louis', 1957)])

function renderShelf(onOpen = vi.fn(), items: CompletionSet[] = [HITCHCOCK, LEAN, CRUISE, KUBRICK, EASTWOOD]) {
  api.fetchCompletionInsights.mockResolvedValue({ items, total: items.length, oldestRefresh: null })
  const client = new QueryClient({ defaultOptions: { queries: { retry: false }, mutations: { retry: false } } })
  render(
    <QueryClientProvider client={client}>
      <MemoryRouter>
        <CompletionShelf onOpen={onOpen} />
      </MemoryRouter>
    </QueryClientProvider>,
  )
  return { onOpen, client }
}

afterEach(() => {
  cleanup()
  vi.clearAllMocks()
  auth.role = 'admin'
})

describe('Closest to complete on Home — AR1 (#449), after AE3 (#355) and AF2 (#372)', () => {
  it('leads with the film that finishes each set one film away, at most two, opening the set', async () => {
    const { onOpen } = renderShelf()
    expect(await screen.findByText('One film from finishing each')).not.toBeNull()
    const kubrick = screen.getByRole('button', { name: /Fear and Desire \(1953\)/ })
    expect(kubrick.textContent).toContain('completes Stanley Kubrick · 12 of 13')
    expect(kubrick.textContent).toContain('On Wanted')
    const eastwood = screen.getByRole('button', { name: /Piano Blues \(2003\)/ })
    expect(eastwood.textContent).toContain('completes Clint Eastwood · 39 of 40')
    expect(eastwood.textContent).not.toContain('On Wanted')
    fireEvent.click(kubrick)
    expect(onOpen).toHaveBeenCalledWith(KUBRICK.id)
  })

  it('keeps the closest actor set in sight, as a row naming what it is missing', async () => {
    renderShelf()
    const cruise = await screen.findByRole('button', { name: /Tom Cruise/ })
    expect(cruise.textContent).toContain('30 of 55')
    expect(cruise.textContent).toContain('Actor · 25 missing')
    expect(cruise.textContent).toContain('Missing: Endless Love (1981), Losin’ It (1983), All the Right Moves (1983)')
    expect(within(cruise).getByText('+22')).not.toBeNull()
    // Three sets in all: the two led by their film and the actor; Hitchcock waits for "All".
    expect(screen.queryByRole('button', { name: /Alfred Hitchcock/ })).toBeNull()
  })

  it('names what is complete, each opening its set, after the rest', async () => {
    const { onOpen } = renderShelf()
    const lean = await screen.findByRole('button', { name: /David Lean/ })
    expect(lean.textContent).toBe('David Lean 15 of 15')
    expect(lean.closest('p')?.textContent).toMatch(/^Completed:/)
    fireEvent.click(lean)
    expect(onOpen).toHaveBeenCalledWith(LEAN.id)
  })

  it('names three complete sets, then +N; and says nothing of completion with none', async () => {
    const done = [1, 2, 3, 4].map((n) => set(`3f2504e0-4f89-41d3-9a0c-0305e82c380${String(n)}`, `Done ${String(n)}`, 10, 10, []))
    renderShelf(vi.fn(), [...done, HITCHCOCK])
    expect((await screen.findByText('Completed:')).closest('p')?.textContent).toContain('+1')
    cleanup()
    renderShelf(vi.fn(), [HITCHCOCK, CRUISE])
    expect(await screen.findByRole('button', { name: /Alfred Hitchcock/ })).not.toBeNull()
    expect(screen.queryByText('Completed:')).toBeNull()
  })

  it('shows the closest set’s films as posters when none is one film away and it has up to three missing', async () => {
    const { onOpen } = renderShelf(vi.fn(), [HITCHCOCK, WILDER, CRUISE])
    const wilder = await screen.findByRole('button', { name: /2 films from finishing Billy Wilder/ })
    expect(wilder.textContent).toContain('Director · 24 of 26')
    expect(wilder.textContent).toContain('Mauvaise Graine (1934)')
    expect(wilder.textContent).toContain('The Spirit of St. Louis (1957)')
    expect(screen.queryByText(/One film from finishing/)).toBeNull()
    // Then the actor, then the next closest.
    expect(screen.getByRole('button', { name: /Tom Cruise/ })).not.toBeNull()
    expect(screen.getByRole('button', { name: /Alfred Hitchcock/ })).not.toBeNull()
    fireEvent.click(wilder)
    expect(onOpen).toHaveBeenCalledWith(WILDER.id)
  })

  it('names what each row is missing, up to three, with +N, when no set is close', async () => {
    renderShelf(vi.fn(), [HITCHCOCK, CRUISE])
    const hitchcock = await screen.findByRole('button', { name: /Alfred Hitchcock/ })
    expect(hitchcock.textContent).toContain('Missing: The Mountain Eagle (1926), The Pleasure Garden (1925), Downhill (1927)')
    expect(within(hitchcock).getByText('+3')).not.toBeNull()
  })

  it('has no buttons but the sets for Craig or Mark: Want and Doesn’t count are on its page', async () => {
    for (const role of ['admin', 'viewer'] as const) {
      auth.role = role
      renderShelf()
      const section = within((await screen.findByRole('heading', { name: 'Closest to complete' })).closest('section') as HTMLElement)
      // One button per set shown: two led by their film, the actor, and the complete one.
      expect(section.getAllByRole('button')).toHaveLength(4)
      expect(section.queryByRole('button', { name: 'Want' })).toBeNull()
      expect(section.queryByRole('button', { name: /Doesn’t count/ })).toBeNull()
      expect(api.addWanted).not.toHaveBeenCalled()
      expect(api.excludeCompletionFilm).not.toHaveBeenCalled()
      cleanup()
    }
  })

  it('names no films for a set whose answer names none, as an older API sends', async () => {
    renderShelf(vi.fn(), [{ ...HITCHCOCK, missingFilms: [] }, { ...KUBRICK, missingFilms: [] }])
    const hitchcock = await screen.findByRole('button', { name: /Alfred Hitchcock/ })
    expect(hitchcock.textContent).toContain('6 missing')
    expect(hitchcock.textContent).not.toContain('Missing:')
    // A set one film away with no film named is a plain row.
    expect((await screen.findByRole('button', { name: /Stanley Kubrick/ })).textContent).toContain('1 missing')
  })
})
