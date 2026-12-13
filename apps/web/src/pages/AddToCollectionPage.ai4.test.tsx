// @vitest-environment happy-dom
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { act, cleanup, fireEvent, render, screen, waitFor, within } from '@testing-library/react'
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

/** Lets a save that a tap may have started reach the mock, before saying none did. */
async function settle() {
  await act(async () => {
    await new Promise<void>((resolve) => setTimeout(resolve, 0))
  })
}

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
import { DuplicateItemError, type DuplicateCheck } from '@/lib/api'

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
    // #408: the answer is held; Add saves, then the film's page opens.
    await settle()
    expect(addMock).not.toHaveBeenCalled()
    fireEvent.click(screen.getByRole('button', { name: 'Add this disc' }))

    expect((await screen.findByTestId('where')).textContent).toBe(`/movies/${MOVIE}?upgraded=1`)
    expect((addMock.mock.calls[0]?.[0] as Record<string, unknown>).confirmDuplicate).toBe('upgrade')
  })
})

/** The film holds a Blu-ray copy; the disc in hand is a 4K. */
const UPGRADE_ON_BLU_RAY: DuplicateCheck = {
  movieId: MOVIE,
  movieTitle: 'Midnight Ferry',
  isDuplicate: true,
  isUpgrade: true,
  bestFormatOwned: 'blu_ray',
  existingCopies: [{ id: '00000000-0000-4000-8000-0000000000b1', formats: ['blu_ray'], locationLabel: 'Back 2nd shelf', condition: null }],
  barcodeCopy: null,
  maybeOwned: null,
}

describe('AddToCollectionPage — #408, the duplicate prompt asks and Add saves', () => {
  it('keeps the form for a scanned disc you own in another format: the place first, then Add', async () => {
    // 13 Dec: a scanned 4K of a film owned on Blu-ray went in at the prompt's first tap, with
    // no place, before the form below it could be used.
    duplicateMock.mockResolvedValue(UPGRADE_ON_BLU_RAY)
    renderPage()
    fireEvent.click(screen.getByRole('button', { name: 'Scan the barcode' }))

    expect(await screen.findByText('You already own this on Blu-ray')).not.toBeNull()
    expect(screen.getByRole('button', { name: 'A separate copy' }).getAttribute('aria-pressed')).toBe('true')
    fireEvent.click(screen.getByRole('button', { name: 'A separate copy' }))
    fireEvent.click(await screen.findByRole('button', { name: 'Front' }))
    fireEvent.click(screen.getByRole('button', { name: '2nd shelf' }))
    // Answering and choosing the place saved nothing; Add saves the disc with both.
    await settle()
    expect(addMock).not.toHaveBeenCalled()
    fireEvent.click(screen.getByRole('button', { name: 'Add to Front · 2nd shelf' }))

    const added = await screen.findByRole('status')
    expect(added.textContent).toContain('Added Midnight Ferry')
    expect(added.textContent).toContain('4K UHD · Front · 2nd shelf')
    const body = addMock.mock.calls[0]?.[0] as Record<string, unknown>
    expect([body.formats, body.section, body.shelf, body.barcode, body.confirmDuplicate]).toEqual([
      ['4k_uhd'],
      'Front',
      '2nd',
      BARCODE,
      'another_copy',
    ])
    // A separate copy stays on the page for the next disc.
    expect(screen.queryByTestId('where')).toBeNull()
  })

  it('drops an upgrade answer when the format changes to one that is not an upgrade', async () => {
    duplicateMock.mockImplementation((_film: unknown, formats: string[]) =>
      Promise.resolve({ ...UPGRADE_ON_BLU_RAY, isUpgrade: formats.includes('4k_uhd') }),
    )
    renderPage()
    await pickByTitle('Paper Kite')
    fireEvent.click(screen.getByRole('button', { name: '4K UHD' }))
    fireEvent.click(await screen.findByRole('button', { name: 'This is an upgrade' }))
    await settle()
    expect(addMock).not.toHaveBeenCalled()
    fireEvent.click(screen.getByRole('button', { name: '4K UHD' }))
    fireEvent.click(screen.getByRole('button', { name: 'DVD' }))
    await waitFor(() => expect(duplicateMock).toHaveBeenLastCalledWith({ movieId: MOVIE }, ['dvd'], expect.anything()))
    expect(await screen.findByText('This film is already in the collection')).not.toBeNull()
    expect(screen.queryByRole('button', { name: 'This is an upgrade' })).toBeNull()
    fireEvent.click(screen.getByRole('button', { name: 'Add this disc' }))

    await waitFor(() => expect(addMock).toHaveBeenCalledTimes(1))
    const body = addMock.mock.calls[0]?.[0] as Record<string, unknown>
    expect([body.formats, body.confirmDuplicate]).toEqual([['dvd'], 'another_copy'])
    expect(await screen.findByText('This visit: Paper Kite.')).not.toBeNull()
    expect(screen.queryByTestId('where')).toBeNull()
  })

  it('asks after a save the check missed, and the answer goes with the next Add', async () => {
    // The preflight check found nothing (it failed, or the box outran it); the server's 409
    // brings the prompt, which asks as before and saves nothing.
    addMock
      .mockRejectedValueOnce(new DuplicateItemError(UPGRADE_ON_BLU_RAY))
      .mockResolvedValue({ item: { movieId: MOVIE }, queued: false })
    renderPage()
    await pickByTitle('Paper Kite')
    fireEvent.click(screen.getByRole('button', { name: '4K UHD' }))
    fireEvent.click(screen.getByRole('button', { name: 'Add this disc' }))

    fireEvent.click(await screen.findByRole('button', { name: 'This is an upgrade' }))
    await settle()
    expect(addMock).toHaveBeenCalledTimes(1)
    expect(screen.queryByText('Could not save that disc.')).toBeNull()
    fireEvent.click(screen.getByRole('button', { name: 'Add this disc' }))

    expect((await screen.findByTestId('where')).textContent).toBe(`/movies/${MOVIE}?upgraded=1`)
    expect((addMock.mock.calls[1]?.[0] as Record<string, unknown>).confirmDuplicate).toBe('upgrade')
  })
})
