// @vitest-environment happy-dom
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { cleanup, fireEvent, render, screen } from '@testing-library/react'
import { MemoryRouter } from 'react-router'
import { afterEach, expect, it, vi } from 'vitest'

import type { CompletionRefresh } from '@mcu/shared'

const api = vi.hoisted(() => ({ fetchCompletionInsights: vi.fn(), refreshCompletionSets: vi.fn() }))

vi.mock('@/context/auth', () => ({ useAuth: () => ({ profile: { id: 'p1', displayName: 'Admin', role: 'admin' } }) }))
vi.mock('@/lib/api', async (importOriginal) => ({ ...(await importOriginal<typeof import('@/lib/api')>()), ...api }))

import { CompletionSets } from './CompletionSets'

const DONE: CompletionRefresh = { created: 0, updated: 7, unchanged: 33, skipped: 0, total: 40, errors: [], dropped: [], missing: [], dryRun: false }
const film = { tmdbId: 1, title: 'A Documentary', year: 1999, setType: 'actor' as const, setName: 'An Actor' }

async function refreshed(result: Partial<CompletionRefresh>) {
  api.fetchCompletionInsights.mockResolvedValue({ items: [], total: 0, oldestRefresh: null })
  api.refreshCompletionSets.mockResolvedValue({ ...DONE, ...result })
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } })
  const invalidated = vi.spyOn(client, 'invalidateQueries')
  render(
    <QueryClientProvider client={client}>
      <MemoryRouter>
        <CompletionSets />
      </MemoryRouter>
    </QueryClientProvider>,
  )
  fireEvent.click(await screen.findByRole('button', { name: 'Refresh from TMDB' }))
  await screen.findByText(/7 updated/)
  return invalidated
}

afterEach(() => {
  cleanup()
  vi.clearAllMocks()
})

it('names an owned film its set still lacks, and each film a rule left out — AS8 (CT60-01)', async () => {
  const invalidated = await refreshed({
    missing: [{ tmdbId: 9, title: 'The Departed', year: 2006, sets: ['Matt Damon', 'Another Set'] }],
    dropped: [
      { ...film, reason: 'self', why: 'there as themselves, or in archive footage' },
      { ...film, tmdbId: 2, title: 'Way Down', reason: 'billing', why: 'billed below the top ten' },
      { ...film, tmdbId: 3, title: 'Only Produced', setType: 'director', reason: 'job', why: 'credited, but not as its director' },
    ],
  })
  expect(screen.getByText('The Departed (2006): Matt Damon, Another Set')).not.toBeNull()
  expect(screen.getByText('1 film you own was left out, and why')).not.toBeNull()
  expect(screen.getByText(/there as themselves, or in archive footage/).textContent).toBe(
    'A Documentary (1999), An Actor: there as themselves, or in archive footage',
  )
  expect(screen.queryByText(/Way Down|Only Produced/)).toBeNull()
  expect(invalidated).toHaveBeenCalledWith({ queryKey: ['attention'] })
})

it('says nothing more when nothing was left out', async () => {
  await refreshed({})
  expect(screen.queryByText(/left out|still does not/)).toBeNull()
})
