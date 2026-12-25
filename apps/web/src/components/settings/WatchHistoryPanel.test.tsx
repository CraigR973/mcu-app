// @vitest-environment happy-dom
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { cleanup, render, screen, waitFor } from '@testing-library/react'
import { MemoryRouter } from 'react-router'
import { afterEach, describe, expect, it, vi } from 'vitest'

import { sinceLabel, WatchHistoryPanel } from './WatchHistoryPanel'

vi.mock('@/lib/api', () => ({
  fetchWatchHistoryStatus: vi.fn(),
  setLetterboxdUsername: vi.fn(),
  syncWatchHistory: vi.fn(),
}))

vi.mock('@/lib/diary-import-api', () => ({
  fetchDiaryImport: vi.fn().mockResolvedValue({
    state: 'none',
    lines: 0,
    filmsMatched: 0,
    alreadyHere: 0,
    toLog: 0,
    toAsk: 0,
    notFound: 0,
    logged: 0,
    asked: 0,
    problem: null,
  }),
  startDiaryImport: vi.fn(),
  confirmDiaryImport: vi.fn(),
  discardDiaryImport: vi.fn(),
}))

import { fetchWatchHistoryStatus } from '@/lib/api'

function renderPanel() {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } })
  return render(
    <QueryClientProvider client={client}>
      <MemoryRouter>
        <WatchHistoryPanel />
      </MemoryRouter>
    </QueryClientProvider>,
  )
}

afterEach(cleanup)

const RUN = {
  id: 'r1',
  startedAt: new Date(Date.now() - 3 * 86_400_000).toISOString(),
  finishedAt: new Date().toISOString(),
  trigger: 'manual',
  entries: 50,
  written: 4,
  alreadyImported: 46,
  ambiguous: 0,
  notInCollection: 0,
  error: null,
}

describe('sinceLabel', () => {
  const now = Date.parse('2026-09-15T12:00:00Z')

  it('counts in days, because the question is about the gap', () => {
    // The feed holds 50 entries and Mark cycles his in about eight weeks. What a reader
    // needs is how long it has been, not what the calendar said.
    expect(sinceLabel('2026-09-15T09:00:00Z', now)).toBe('today')
    expect(sinceLabel('2026-09-14T09:00:00Z', now)).toBe('yesterday')
    expect(sinceLabel('2026-09-01T12:00:00Z', now)).toBe('14 days ago')
  })

  it('switches to a date once the gap is past the feed window', () => {
    // Beyond eight weeks the count stops being informative — entries have already been
    // lost — so it reads as a date instead of a large and reassuringly precise number.
    expect(sinceLabel('2026-01-01T12:00:00Z', now)).toMatch(/^on /)
  })

  it('does not produce NaN for an unparseable timestamp', () => {
    expect(sinceLabel('not a date', now)).toBe('at an unknown time')
  })
})

describe('WatchHistoryPanel', () => {
  it('says when the sync last ran — the criterion this panel exists for', async () => {
    vi.mocked(fetchWatchHistoryStatus).mockResolvedValue({
      letterboxdUsername: 'CraigR973',
      lastSync: RUN,
      watchCount: 1173,
      readNothingUtc: null,
    })

    renderPanel()

    expect(await screen.findByText('3 days ago')).not.toBeNull()
    expect(screen.getByText(/1,173 watches logged/)).not.toBeNull()
    expect(screen.getByText('CraigR973')).not.toBeNull()
  })

  it('says so plainly when it has never run', async () => {
    vi.mocked(fetchWatchHistoryStatus).mockResolvedValue({
      letterboxdUsername: 'markr973',
      lastSync: null,
      watchCount: 0,
      readNothingUtc: null,
    })

    renderPanel()
    expect(await screen.findByText(/not synced yet\./)).not.toBeNull()
  })

  it("says the feed's window and that the app syncs weekly (Batch X5, UX48-04)", async () => {
    vi.mocked(fetchWatchHistoryStatus).mockResolvedValue({
      letterboxdUsername: 'markr973',
      lastSync: RUN,
      watchCount: 972,
      readNothingUtc: null,
    })

    renderPanel()
    expect(
      await screen.findByText(/Letterboxd’s feed holds your last 50 diary entries\. The app syncs weekly; last synced/),
    ).not.toBeNull()
  })

  it('shows a failed run as failed rather than as a successful one', async () => {
    // A sync that failed and left no visible trace is indistinguishable from one that
    // never ran, which is the expensive confusion given the 50-entry cap.
    vi.mocked(fetchWatchHistoryStatus).mockResolvedValue({
      letterboxdUsername: 'CraigR973',
      lastSync: { ...RUN, error: 'HTTPStatusError: 503', written: 0 },
      watchCount: 12,
      readNothingUtc: null,
    })

    renderPanel()
    expect(await screen.findByText(/and it failed/)).not.toBeNull()
    expect(screen.getByRole('alert').textContent).toContain('503')
  })

  it('asks for a username before offering a sync that cannot work', async () => {
    vi.mocked(fetchWatchHistoryStatus).mockResolvedValue({
      letterboxdUsername: null,
      lastSync: null,
      watchCount: 0,
      readNothingUtc: null,
    })

    renderPanel()

    await waitFor(() => {
      expect(screen.getByLabelText('Letterboxd username')).not.toBeNull()
    })
    const syncButton = screen.getByRole('button', { name: /sync now/i }) as HTMLButtonElement
    expect(syncButton.disabled).toBe(true)
  })

  it('says everyone using the app sees what you watched and your ratings (AS5)', async () => {
    vi.mocked(fetchWatchHistoryStatus).mockResolvedValue({ letterboxdUsername: null, lastSync: null, watchCount: 0, readNothingUtc: null })
    renderPanel()

    expect(await screen.findByText(/Everyone using the app sees what you watched and your ratings\./)).not.toBeNull()
  })

  it('names a diary that read nothing, and what to check (AS5, UX62-05)', async () => {
    vi.mocked(fetchWatchHistoryStatus).mockResolvedValue({
      letterboxdUsername: 'robin_watches',
      lastSync: { ...RUN, entries: 0, written: 0, alreadyImported: 0 },
      watchCount: 0,
      readNothingUtc: '2026-12-19T16:02:00Z',
    })
    renderPanel()

    const line = await screen.findByText(/^Letterboxd returned no diary entries/)
    expect(line.closest('[role="status"]')).not.toBeNull()
    expect(line.textContent).toBe(
      'Letterboxd returned no diary entries for robin_watches. Check the name is right and your diary is public, or log a film there first.',
    )
  })

  it('says nothing of an empty read when the last read found entries', async () => {
    vi.mocked(fetchWatchHistoryStatus).mockResolvedValue({ letterboxdUsername: 'CraigR973', lastSync: RUN, watchCount: 1173, readNothingUtc: null })
    renderPanel()

    expect(await screen.findByText('3 days ago')).not.toBeNull()
    expect(screen.queryByText(/returned no diary entries/)).toBeNull()
  })

  it('offers the whole diary from Letterboxd\'s export, below the sync — AJ4', async () => {
    vi.mocked(fetchWatchHistoryStatus).mockResolvedValue({
      letterboxdUsername: null,
      lastSync: null,
      watchCount: 0,
      readNothingUtc: null,
    })
    renderPanel()

    expect(await screen.findByRole('heading', { name: 'Bring in your whole diary' })).toBeTruthy()
    expect(screen.getByRole('button', { name: 'Choose your export' })).toBeTruthy()
  })
})
