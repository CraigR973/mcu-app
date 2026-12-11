// @vitest-environment happy-dom
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { cleanup, fireEvent, render, screen, within } from '@testing-library/react'
import { MemoryRouter } from 'react-router'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import type { SpecBackfill, SpecQueue } from '@/lib/api'

const { backfillMock, queueMock, acceptMock, skipMock, startMock, standardMock, skippedMock, reopenMock } = vi.hoisted(() => ({
  backfillMock: vi.fn(),
  queueMock: vi.fn(),
  acceptMock: vi.fn(),
  skipMock: vi.fn(),
  startMock: vi.fn(),
  standardMock: vi.fn(),
  skippedMock: vi.fn(),
  reopenMock: vi.fn(),
}))
vi.mock('@/lib/api', async (importOriginal) => ({
  ...(await importOriginal<typeof import('@/lib/api')>()),
  fetchSpecBackfill: backfillMock,
  fetchSpecQueue: queueMock,
  acceptSpecPage: acceptMock,
  skipSpecDisc: skipMock,
  startSpecBatch: startMock,
  takeShelfStandard: standardMock,
  fetchSkippedSpecs: skippedMock,
  reopenSpecDisc: reopenMock,
}))

import SpecsPage from './SpecsPage'

const LOOKUP = '00000000-0000-4000-8000-000000000011'

const BACKFILL: SpecBackfill = {
  searchConfigured: true,
  halted: false,
  haltedReason: null,
  coverage: { discs: 1250, withSpecs: 140, accepted: 12, needsYou: 55, noMatch: 5, skipped: 1, notSearched: 1037 },
  run: {
    id: '00000000-0000-4000-8000-000000000001',
    trigger: 'job',
    status: 'budget_spent',
    startedAt: '2026-09-25T02:00:00Z',
    finishedAt: '2026-09-25T02:16:00Z',
    searchBudget: 150,
    searches: 150,
    searched: 150,
    accepted: 88,
    queued: 55,
    noMatch: 5,
    restored: 2,
    fetchBudget: 150,
    fetched: 88,
    applied: 86,
    sentBack: 2,
    fetchFailed: 0,
    lastError: null,
  },
  searchesThisMonth: 150,
  monthlyCeiling: 1500,
  searchesPerRun: 150,
  fetchesPerRun: 150,
}

const PAGE = { standard: false, label: null, released: null, formatLabel: 'Blu-ray', packaging: false }

const QUEUE: SpecQueue = {
  total: 60,
  shelves: [
    { place: 'Front|4th', label: 'Front, 4th shelf', discs: 2 },
    { place: 'Back|1st', label: 'Back, 1st shelf', discs: 58 },
  ],
  place: 'Front|4th',
  items: [
    {
      lookupId: LOOKUP,
      collectionItemId: '00000000-0000-4000-8000-000000000012',
      movieId: '00000000-0000-4000-8000-000000000013',
      filmTitle: 'Fight Club',
      year: 1999,
      formatCode: 'blu_ray',
      location: 'Front 4th shelf',
      status: 'needs_you',
      note: '3 UK editions match. Pick the one on the shelf.',
      searchQuery: 'site:blu-ray.com Fight Club Blu-ray United Kingdom',
      place: 'Front|4th',
      placeLabel: 'Front, 4th shelf',
      standardUrl: null,
      candidates: [
        {
          ...PAGE,
          url: 'https://www.blu-ray.com/movies/Fight-Club-Blu-ray/114797/',
          title: 'Fight Club Blu-ray (MetalPak) (United Kingdom)',
          country: 'United Kingdom',
          edition: 'MetalPak',
          matches: true,
          origin: 'search',
          packaging: true,
          released: '2011-05-02',
        },
        {
          ...PAGE,
          url: 'https://www.blu-ray.com/movies/Fight-Club-Blu-ray/41252/',
          title: 'Fight Club Blu-ray (Eureka Classics | Limited Edition) (United Kingdom)',
          country: 'United Kingdom',
          edition: 'Limited Edition',
          matches: true,
          origin: 'search',
          label: 'Eureka',
        },
        {
          ...PAGE,
          url: 'https://www.blu-ray.com/movies/Fight-Club-Blu-ray/5587/',
          title: 'The page the 10 Sep test used; its edition was not confirmed',
          country: null,
          edition: null,
          matches: false,
          origin: 'restored',
          formatLabel: null,
        },
      ],
    },
    {
      lookupId: '00000000-0000-4000-8000-000000000021',
      collectionItemId: '00000000-0000-4000-8000-000000000022',
      movieId: '00000000-0000-4000-8000-000000000023',
      filmTitle: 'Pushover',
      year: 1954,
      formatCode: 'blu_ray',
      location: null,
      status: 'needs_you',
      note: '2 UK editions match. Pick the one on the shelf.',
      searchQuery: null,
      place: 'Front|4th',
      placeLabel: 'Front, 4th shelf',
      standardUrl: 'https://www.blu-ray.com/movies/Pushover-Blu-ray/11/',
      candidates: [
        {
          ...PAGE,
          url: 'https://www.blu-ray.com/movies/Pushover-Blu-ray/11/',
          title: 'Pushover Blu-ray (Indicator Series) (United Kingdom)',
          country: 'United Kingdom',
          edition: null,
          matches: true,
          origin: 'search',
          standard: true,
          label: 'Indicator',
          released: '2024-03-25',
        },
        {
          ...PAGE,
          url: 'https://www.blu-ray.com/movies/Pushover-Blu-ray/12/',
          title: 'Pushover Blu-ray (SteelBook) (United Kingdom)',
          country: 'United Kingdom',
          edition: 'SteelBook',
          matches: true,
          origin: 'search',
          packaging: true,
        },
      ],
    },
  ],
}

function renderPage() {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false }, mutations: { retry: false } } })
  render(
    <QueryClientProvider client={client}>
      <MemoryRouter>
        <SpecsPage />
      </MemoryRouter>
    </QueryClientProvider>,
  )
}

beforeEach(() => {
  backfillMock.mockReset().mockResolvedValue(BACKFILL)
  queueMock.mockReset().mockResolvedValue(QUEUE)
  acceptMock.mockReset().mockResolvedValue({ lookupId: LOOKUP, status: 'accepted', acceptedUrl: null, how: 'confirmed' })
  skipMock.mockReset().mockResolvedValue({ lookupId: LOOKUP, status: 'skipped', acceptedUrl: null, how: null })
  startMock.mockReset()
  standardMock.mockReset().mockResolvedValue({ accepted: ['00000000-0000-4000-8000-000000000021'], left: [] })
  skippedMock.mockReset().mockResolvedValue({
    total: 1,
    items: [
      {
        lookupId: '00000000-0000-4000-8000-000000000031',
        movieId: '00000000-0000-4000-8000-000000000032',
        filmTitle: 'Raw Deal',
        year: 1948,
        formatCode: 'blu_ray',
        place: 'Garage|',
        placeLabel: 'Garage',
        note: 'No UK page on Blu-ray.com: marked by hand.',
        decidedAt: '2026-12-11T20:00:00',
      },
    ],
  })
  reopenMock.mockReset().mockResolvedValue({ lookupId: '00000000-0000-4000-8000-000000000031', status: 'needs_you', acceptedUrl: null, how: null })
})

afterEach(() => {
  cleanup()
})

describe('SpecsPage — Batch T7', () => {
  it('reports coverage against the Blu-ray and 4K discs, and the month’s searches', async () => {
    renderPage()
    expect(await screen.findByText('140 of 1,250 discs have specs')).not.toBeNull()
    expect(screen.getByText(/Brave searches this month: 150 of 1,500/)).not.toBeNull()
    expect(screen.getByText(/2 restored from 10 Sep/)).not.toBeNull()
  })

  it('lists the shelves in order with their counts, the first one open (AI2)', async () => {
    renderPage()
    const first = await screen.findByRole('button', { name: /Front, 4th shelf/ })
    expect(first.getAttribute('aria-expanded')).toBe('true')
    expect(first.textContent).toContain('2')
    const back = screen.getByRole('button', { name: /Back, 1st shelf/ })
    expect(back.getAttribute('aria-expanded')).toBe('false')
    expect(screen.getByRole('heading', { name: 'Need you (60)' })).not.toBeNull()
    expect(queueMock).toHaveBeenCalledWith(null)
    fireEvent.click(back)
    await vi.waitFor(() => expect(queueMock).toHaveBeenCalledWith('Back|1st'))
  })

  it('says what each UK page is, with other pages folded away and the 10 Sep page flagged', async () => {
    renderPage()
    const card = within(await screen.findByRole('article', { name: 'Fight Club' }))
    expect(card.getByText('1999 · Blu-ray · Front 4th shelf')).not.toBeNull()
    expect(card.getByText('3 UK editions match. Pick the one on the shelf.')).not.toBeNull()
    const uk = within(card.getByRole('list', { name: 'UK pages for Fight Club' }))
    expect(uk.getByText('MetalPak')).not.toBeNull()
    expect(uk.getByText('2 May 2011 · Blu-ray')).not.toBeNull()
    expect(uk.getByText('Limited Edition')).not.toBeNull()
    expect(uk.getByText('Eureka · Blu-ray')).not.toBeNull()
    expect(card.getByText(/1 other page/)).not.toBeNull()
    expect(card.getByText('Used on 10 Sep')).not.toBeNull()
    const pushover = within(screen.getByRole('article', { name: 'Pushover' }))
    expect(pushover.getByText('Standard')).not.toBeNull()
    expect(pushover.getByText('Indicator · 25 Mar 2024 · Blu-ray')).not.toBeNull()
  })

  it('uses the page Craig picks, and nothing more', async () => {
    renderPage()
    const card = within(await screen.findByRole('article', { name: 'Fight Club' }))
    // AI2: the standard release first, other editions next, SteelBooks and the like last.
    const pages = within(card.getByRole('list', { name: 'UK pages for Fight Club' })).getAllByRole('listitem')
    expect(pages.map((page) => page.querySelector('p')?.textContent)).toEqual(['Limited Edition', 'MetalPak'])
    fireEvent.click(within(pages[1]).getByRole('button', { name: /Use this page/ }))
    await vi.waitFor(() => expect(acceptMock).toHaveBeenCalledTimes(1))
    expect(acceptMock).toHaveBeenCalledWith(LOOKUP, 'https://www.blu-ray.com/movies/Fight-Club-Blu-ray/114797/')
    expect(startMock).not.toHaveBeenCalled()
  })

  it('takes a pasted link, or No UK page', async () => {
    renderPage()
    const card = within(await screen.findByRole('article', { name: 'Fight Club' }))
    fireEvent.change(card.getByRole('textbox', { name: /Blu-ray.com link for Fight Club/ }), {
      target: { value: ' https://www.blu-ray.com/movies/Fight-Club-Blu-ray/6715/ ' },
    })
    fireEvent.click(card.getByRole('button', { name: 'Use link' }))
    await vi.waitFor(() =>
      expect(acceptMock).toHaveBeenCalledWith(LOOKUP, 'https://www.blu-ray.com/movies/Fight-Club-Blu-ray/6715/'),
    )
    fireEvent.click(card.getByRole('button', { name: /No UK page/ }))
    await vi.waitFor(() => expect(skipMock).toHaveBeenCalledWith(LOOKUP))
  })

  it('lists a shelf’s standard releases before taking them in one tap (AI2)', async () => {
    renderPage()
    const tap = within(await screen.findByRole('region', { name: 'Standard releases on Front, 4th shelf' }))
    expect(tap.getByText(/1 disc here has one standard UK release/)).not.toBeNull()
    fireEvent.click(tap.getByRole('button', { name: 'Check it' }))
    expect(tap.getByText(/Standard · Indicator · 25 Mar 2024 · Blu-ray/)).not.toBeNull()
    expect(standardMock).not.toHaveBeenCalled()
    fireEvent.click(tap.getByRole('button', { name: /Take the standard release/ }))
    await vi.waitFor(() =>
      expect(standardMock).toHaveBeenCalledWith([
        { lookupId: '00000000-0000-4000-8000-000000000021', url: 'https://www.blu-ray.com/movies/Pushover-Blu-ray/11/' },
      ]),
    )
  })

  it('lists the discs with no UK page only when opened, and puts one back (AI2)', async () => {
    renderPage()
    const heading = await screen.findByRole('button', { name: /No UK page \(1\)/ })
    expect(skippedMock).not.toHaveBeenCalled()
    fireEvent.click(heading)
    expect(await screen.findByText('1948 · Blu-ray · Garage')).not.toBeNull()
    fireEvent.click(screen.getByRole('button', { name: 'Look again at Raw Deal' }))
    await vi.waitFor(() => expect(reopenMock).toHaveBeenCalledWith('00000000-0000-4000-8000-000000000031'))
  })

  it('says when searching is not set up, and hides the button when halted', async () => {
    backfillMock.mockResolvedValue({ ...BACKFILL, searchConfigured: false, halted: true, haltedReason: 'Blu-ray.com answered 403' })
    renderPage()
    expect(await screen.findByText(/the Brave key is missing/)).not.toBeNull()
    expect(screen.getByRole('alert').textContent).toContain('Blu-ray.com answered 403')
    expect(screen.queryByRole('button', { name: /Run a batch now/ })).toBeNull()
  })

  it('reports a batch that could not start', async () => {
    startMock.mockResolvedValue({ outcome: 'nothing_due', run: null })
    renderPage()
    fireEvent.click(await screen.findByRole('button', { name: /Run a batch now/ }))
    expect(await screen.findByText('Nothing to search for or fetch right now.')).not.toBeNull()
  })
})
