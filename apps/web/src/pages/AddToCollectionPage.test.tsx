// @vitest-environment happy-dom
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { cleanup, fireEvent, render, screen } from '@testing-library/react'
import { MemoryRouter } from 'react-router'
import { afterEach, describe, expect, it, vi } from 'vitest'

import AddToCollectionPage from './AddToCollectionPage'

const BARCODE = '5051892211475'

afterEach(cleanup)

vi.mock('@/components/collection/BarcodeLookupPanel', () => ({
  default: ({
    onBarcodeChange,
    onManualSearch,
  }: {
    onBarcodeChange: (barcode: string | null) => void
    onManualSearch: (barcode: string, hint: { formats: string[]; owned: boolean }) => void
  }) => (
    <div>
      <button type="button" onClick={() => onBarcodeChange(BARCODE)}>
        Simulate scan
      </button>
      <button type="button" onClick={() => onBarcodeChange(null)}>
        Simulate scan again
      </button>
      <button type="button" onClick={() => onManualSearch(BARCODE, { formats: [], owned: false })}>
        Simulate manual fallback
      </button>
    </div>
  ),
}))

function renderPage() {
  const client = new QueryClient({
    defaultOptions: { queries: { retry: false }, mutations: { retry: false } },
  })
  return render(
    <QueryClientProvider client={client}>
      <MemoryRouter>
        <AddToCollectionPage />
      </MemoryRouter>
    </QueryClientProvider>,
  )
}

describe('AddToCollectionPage barcode handoff', () => {
  it('gives a scan being matched the screen, and brings the title search back on Scan again — AI4', () => {
    renderPage()
    expect(screen.getByRole('searchbox', { name: 'Search by title' })).not.toBeNull()

    fireEvent.click(screen.getByRole('button', { name: 'Simulate scan' }))
    expect(screen.queryByRole('searchbox', { name: 'Search by title' })).toBeNull()

    fireEvent.click(screen.getByRole('button', { name: 'Simulate scan again' }))
    expect(screen.getByRole('searchbox', { name: 'Search by title' })).not.toBeNull()
    expect(screen.queryByText(`Finding barcode ${BARCODE} by title`)).toBeNull()
  })

  it('retains the barcode when the lookup deliberately falls back to title search, until Scan instead', () => {
    renderPage()

    fireEvent.click(screen.getByRole('button', { name: 'Simulate manual fallback' }))

    expect(screen.getByText(`Finding barcode ${BARCODE} by title`)).toBeTruthy()
    expect(screen.getByRole('searchbox', { name: 'Search by title' })).not.toBeNull()
    expect(screen.queryByRole('button', { name: 'Simulate scan' })).toBeNull()

    fireEvent.click(screen.getByRole('button', { name: 'Scan instead' }))
    expect(screen.queryByText(`Finding barcode ${BARCODE} by title`)).toBeNull()
    expect(screen.getByRole('button', { name: 'Simulate scan' })).not.toBeNull()
  })
})
