// @vitest-environment happy-dom
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import { renderToStaticMarkup } from 'react-dom/server'
import { afterEach, describe, expect, it, vi } from 'vitest'

const { lookupMock, confirmMock } = vi.hoisted(() => ({ lookupMock: vi.fn(), confirmMock: vi.fn() }))
vi.mock('@/lib/api', async (importOriginal) => ({
  ...(await importOriginal<typeof import('@/lib/api')>()),
  lookupBarcode: lookupMock,
  confirmBarcode: confirmMock,
}))

import BarcodeLookupPanel from './BarcodeLookupPanel'

afterEach(() => {
  cleanup()
  vi.clearAllMocks()
})

describe('BarcodeLookupPanel', () => {
  it('starts with one big scan button, the typed digits a link away', () => {
    const client = new QueryClient({ defaultOptions: { mutations: { retry: false } } })
    const html = renderToStaticMarkup(
      <QueryClientProvider client={client}>
        <BarcodeLookupPanel
          onConfirmed={async () => {}}
          onManualSearch={() => {}}
          onBarcodeChange={() => {}}
        />
      </QueryClientProvider>,
    )

    expect(html).toContain('Scan the barcode')
    expect(html).toContain('Type the barcode digits instead')
    // Camera permission is requested only from a click; the initial render never opens it.
    expect(html).not.toContain('Looking for an EAN or UPC')
  })

  it('asks "Is this the disc?" with the listings’ format, and hands the format on with the film — AI4', async () => {
    lookupMock.mockResolvedValue({
      barcode: '5051892211475',
      source: 'ebay',
      alreadyOwned: false,
      candidates: [
        {
          title: 'Midnight Ferry',
          source: 'ebay',
          confidence: 0.7,
          movieId: null,
          tmdbId: 4242,
          year: 2009,
          posterPath: null,
          evidence: "eBay listings for this barcode read as 'midnight ferry'",
        },
      ],
      formats: ['blu_ray'],
    })
    confirmMock.mockResolvedValue({})
    const onConfirmed = vi.fn().mockResolvedValue(undefined)
    const client = new QueryClient({ defaultOptions: { mutations: { retry: false } } })
    render(
      <QueryClientProvider client={client}>
        <BarcodeLookupPanel onConfirmed={onConfirmed} onManualSearch={() => {}} onBarcodeChange={() => {}} />
      </QueryClientProvider>,
    )

    fireEvent.click(screen.getByRole('button', { name: 'Type the barcode digits instead' }))
    fireEvent.change(screen.getByRole('textbox', { name: 'Barcode digits' }), { target: { value: '5051892211475' } })
    fireEvent.click(screen.getByRole('button', { name: 'Look up' }))

    expect(await screen.findByRole('heading', { name: 'Is this the disc?' })).not.toBeNull()
    // The title is its own words, and a space keeps the year from running into it.
    expect(screen.getByText('Midnight Ferry').parentElement?.textContent).toBe('Midnight Ferry 2009')
    expect(screen.getByText('Blu-ray')).not.toBeNull()
    // The jargon the screen used to show (AI4's list of what was clunky).
    expect(document.body.textContent).not.toMatch(/Confirmation required|eBay \+ TMDB/i)
    expect(screen.getByRole('button', { name: 'No, search by title' })).not.toBeNull()

    fireEvent.click(screen.getByRole('button', { name: 'Yes, this is it' }))

    await waitFor(() => expect(onConfirmed).toHaveBeenCalledTimes(1))
    expect(onConfirmed.mock.calls[0]?.[1]).toBe('5051892211475')
    expect(onConfirmed.mock.calls[0]?.[2]).toEqual({ formats: ['blu_ray'], owned: false })
  })
})
