// @vitest-environment happy-dom
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { cleanup, fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import { MemoryRouter, Route, Routes, useLocation } from 'react-router'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

const { searchMock, duplicateMock, addMock, confirmMock } = vi.hoisted(() => ({
  searchMock: vi.fn(),
  duplicateMock: vi.fn(),
  addMock: vi.fn(),
  confirmMock: vi.fn(),
}))

vi.mock('@/lib/api', async (importOriginal) => ({
  ...(await importOriginal<typeof import('@/lib/api')>()),
  searchTmdb: searchMock,
  checkDuplicate: duplicateMock,
  confirmBarcode: confirmMock,
  fetchFacets: vi.fn().mockResolvedValue({
    sections: [
      {
        section: 'Front',
        movieCount: 2,
        itemCount: 2,
        shelves: [
          { shelf: '1st', label: '1st shelf', movieCount: 1, itemCount: 1 },
          { shelf: '2nd', label: '2nd shelf', movieCount: 1, itemCount: 1 },
        ],
      },
    ],
    allSections: ['Front', 'Back', 'Garage'],
    unsectionedItemCount: 0,
    decades: [],
    undatedMovieCount: 0,
    discsWithSpecs: 0,
  }),
}))
vi.mock('@/lib/sync', () => ({ addOrQueue: addMock }))

const BARCODE = '5051892211475'
const MOVIE = '00000000-0000-4000-8000-0000000000a4'

vi.mock('@/components/collection/BarcodeLookupPanel', () => ({
  default: ({
    scanLabel,
    onBarcodeChange,
    onConfirmed,
  }: {
    scanLabel: string
    onBarcodeChange: (barcode: string | null) => void
    onConfirmed: (candidate: unknown, barcode: string, hint: { formats: string[]; owned: boolean }) => Promise<void>
  }) => (
    <button
      type="button"
      onClick={() => {
        onBarcodeChange(BARCODE)
        void onConfirmed(
          { title: 'Midnight Ferry', source: 'ebay', confidence: 0.7, movieId: MOVIE, tmdbId: null, year: 2009, posterPath: null, evidence: null },
          BARCODE,
          { formats: ['4k_uhd'], owned: false },
        )
      }}
    >
      {scanLabel}
    </button>
  ),
}))

import AddToCollectionPage from './AddToCollectionPage'

function Where() {
  const location = useLocation()
  return <p data-testid="where">{`${location.pathname}${location.search}`}</p>
}

function renderPage() {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false }, mutations: { retry: false } } })
  return render(
    <QueryClientProvider client={client}>
      <MemoryRouter initialEntries={['/collection/add']}>
        <Routes>
          <Route path="/collection/add" element={<AddToCollectionPage />} />
          <Route path="/movies/:id" element={<Where />} />
        </Routes>
      </MemoryRouter>
    </QueryClientProvider>,
  )
}

async function pickByTitle(words: string) {
  fireEvent.change(screen.getByRole('searchbox', { name: 'Search by title' }), { target: { value: words } })
  fireEvent.click(screen.getByRole('button', { name: /^Search$/ }))
  const films = await screen.findByRole('list', { name: 'Films found' })
  fireEvent.click(await within(films).findByRole('button', { name: new RegExp(words) }))
}

beforeEach(() => {
  searchMock.mockImplementation((words: string) =>
    Promise.resolve({
      query: words,
      results: [{ tmdbId: 4242, title: words, year: 2010, overview: '', posterPath: null, inCollection: true, movieId: MOVIE }],
      series: [],
    }),
  )
  duplicateMock.mockResolvedValue({ isDuplicate: false, existingCopies: [], isUpgrade: false, bestFormatOwned: null, barcodeCopy: null, maybeOwned: null })
  addMock.mockResolvedValue({ item: { movieId: MOVIE }, queued: false })
  confirmMock.mockResolvedValue({})
})

afterEach(() => {
  cleanup()
  vi.clearAllMocks()
})

describe('AddToCollectionPage — AI4 (#406), the next disc one tap away', () => {
  it('stays after Add, says what was added, and starts the next disc with its format and place', async () => {
    renderPage()
    await pickByTitle('Paper Kite')
    // The film folds to one line, and the form starts right under it.
    expect(screen.getByRole('region', { name: 'The film' }).textContent).toContain('Paper Kite')
    fireEvent.click(screen.getByRole('button', { name: 'Blu-ray' }))
    fireEvent.click(await screen.findByRole('button', { name: 'Front' }))
    fireEvent.click(screen.getByRole('button', { name: '2nd shelf' }))
    expect(screen.getByText('Kept for the next disc too.')).not.toBeNull()
    fireEvent.click(screen.getByRole('button', { name: 'Add to Front · 2nd shelf' }))

    const added = await screen.findByRole('status')
    expect(added.textContent).toContain('Added Paper Kite')
    expect(added.textContent).toContain('Blu-ray · Front · 2nd shelf')
    expect(within(added).getByRole('link', { name: 'Open film' }).getAttribute('href')).toBe(`/movies/${MOVIE}`)
    expect(screen.getByRole('heading', { name: 'Next disc?' })).not.toBeNull()
    expect(screen.getByRole('button', { name: 'Scan the next disc' })).not.toBeNull()
    expect(screen.getByText('Blu-ray, Front · 2nd shelf')).not.toBeNull()
    expect(screen.getByText('This visit: Paper Kite.')).not.toBeNull()
    expect(screen.queryByTestId('where')).toBeNull()

    await pickByTitle('Canal At Dusk')
    expect(screen.getByRole('button', { name: 'Blu-ray' }).getAttribute('aria-pressed')).toBe('true')
    expect(screen.getByRole('button', { name: 'Front' }).getAttribute('aria-pressed')).toBe('true')
    expect(screen.getByText('As your last disc. Tick two only for a combo pack.')).not.toBeNull()
    expect(screen.getByText('Same place as your last disc.')).not.toBeNull()
    fireEvent.click(screen.getByRole('button', { name: 'Add to Front · 2nd shelf' }))

    expect(await screen.findByText('This visit: Paper Kite, Canal At Dusk.')).not.toBeNull()
    const second = addMock.mock.calls[1]?.[0] as Record<string, unknown>
    expect([second.formats, second.section, second.shelf, second.notes]).toEqual([['blu_ray'], 'Front', '2nd', null])
  })

  it('ticks the format a scan names, and says so', async () => {
    renderPage()
    fireEvent.click(screen.getByRole('button', { name: 'Scan the barcode' }))

    expect(await screen.findByText('Ticked from the shop listings. Tick two only for a combo pack.')).not.toBeNull()
    expect(screen.getByRole('button', { name: '4K UHD' }).getAttribute('aria-pressed')).toBe('true')
    expect(screen.getByText('barcode saved')).not.toBeNull()
    fireEvent.click(screen.getByRole('button', { name: 'Add this disc' }))
    await waitFor(() => expect(addMock).toHaveBeenCalledTimes(1))
    expect((addMock.mock.calls[0]?.[0] as Record<string, unknown>).barcode).toBe(BARCODE)
  })

  it('says a disc added offline waits on the phone', async () => {
    addMock.mockResolvedValue({ item: null, queued: true })
    renderPage()
    await pickByTitle('Paper Kite')
    fireEvent.click(screen.getByRole('button', { name: 'DVD' }))
    fireEvent.click(screen.getByRole('button', { name: 'Add this disc' }))

    const added = await screen.findByRole('status')
    expect(added.textContent).toContain('Saved Paper Kite on this phone')
    expect(added.textContent).toContain('It goes up when you are back online.')
  })

  it('still takes an upgrade to the film’s page, where the old disc is listed (§4.2)', async () => {
    duplicateMock.mockResolvedValue({
      isDuplicate: true,
      isUpgrade: true,
      bestFormatOwned: 'blu_ray',
      existingCopies: [{ id: 'copy-1', formats: ['blu_ray'], locationLabel: 'Front 1st shelf' }],
      barcodeCopy: null,
      maybeOwned: null,
    })
    renderPage()
    await pickByTitle('Paper Kite')
    fireEvent.click(screen.getByRole('button', { name: '4K UHD' }))
    fireEvent.click(await screen.findByRole('button', { name: 'This is an upgrade' }))

    expect((await screen.findByTestId('where')).textContent).toBe(`/movies/${MOVIE}?upgraded=1`)
  })
})
