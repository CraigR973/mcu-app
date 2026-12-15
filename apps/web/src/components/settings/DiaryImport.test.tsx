// @vitest-environment happy-dom
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import { MemoryRouter } from 'react-router'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import type { DiaryImport as DiaryImportStatus } from '@mcu/shared/diary-import'

import { DiaryImport } from './DiaryImport'

vi.mock('@/lib/diary-import-api', () => ({
  fetchDiaryImport: vi.fn(),
  startDiaryImport: vi.fn(),
  confirmDiaryImport: vi.fn(),
  discardDiaryImport: vi.fn(),
}))

import {
  confirmDiaryImport,
  discardDiaryImport,
  fetchDiaryImport,
  startDiaryImport,
} from '@/lib/diary-import-api'

const NONE: DiaryImportStatus = {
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
}

function shows(status: Partial<DiaryImportStatus>) {
  vi.mocked(fetchDiaryImport).mockResolvedValue({ ...NONE, ...status })
}

function renderImport() {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } })
  return render(
    <QueryClientProvider client={client}>
      <MemoryRouter>
        <DiaryImport />
      </MemoryRouter>
    </QueryClientProvider>,
  )
}

beforeEach(() => vi.clearAllMocks())
afterEach(cleanup)

describe('DiaryImport — AJ4', () => {
  it('asks for the export, and sends the chosen file as it is', async () => {
    shows({})
    const planning = { ...NONE, state: 'planning' as const, lines: 3 }
    vi.mocked(startDiaryImport).mockResolvedValue(planning)
    renderImport()

    expect(await screen.findByRole('button', { name: 'Choose your export' })).toBeTruthy()
    expect(screen.getByText(/upload the ZIP it gives you, or the diary.csv inside it/)).toBeTruthy()
    const file = new File(['Date,Name'], 'letterboxd-someone.zip', { type: 'application/zip' })
    fireEvent.change(screen.getByLabelText('Letterboxd export file'), { target: { files: [file] } })

    await waitFor(() => expect(startDiaryImport).toHaveBeenCalled())
    expect(vi.mocked(startDiaryImport).mock.calls[0][0]).toBe(file)
    expect(await screen.findByText(/Reading your diary: 3 entries, 0 films matched so far/)).toBeTruthy()
  })

  it('shows the plan as counts and brings it in only at the tap', async () => {
    shows({ state: 'ready', lines: 12, alreadyHere: 2, toLog: 8, toAsk: 1, notFound: 1 })
    vi.mocked(confirmDiaryImport).mockResolvedValue({ ...NONE, state: 'importing', lines: 12 })
    renderImport()

    const plan = await screen.findByRole('list', { name: 'What your diary holds' })
    expect(plan.textContent).toContain('12 entries in your diary')
    expect(plan.textContent).toContain('2 are already here')
    expect(plan.textContent).toContain('8 watches to log')
    expect(plan.textContent).toContain('1 film to ask you about, in Needs you')
    expect(plan.textContent).toContain('1 entry no film could be found for, left out')
    expect(confirmDiaryImport).not.toHaveBeenCalled()

    fireEvent.click(screen.getByRole('button', { name: 'Bring them in' }))
    await waitFor(() => expect(confirmDiaryImport).toHaveBeenCalled())
    expect(await screen.findByText('Logging your watches.')).toBeTruthy()
  })

  it('says when everything is already here, with nothing to bring in', async () => {
    shows({ state: 'ready', lines: 3, alreadyHere: 3 })
    renderImport()

    expect(await screen.findByText('Everything in this diary is already here.')).toBeTruthy()
    expect(screen.queryByRole('button', { name: 'Bring them in' })).toBeNull()
    expect(screen.getByRole('button', { name: 'Done' })).toBeTruthy()
  })

  it('says what was logged and where the questions wait', async () => {
    shows({ state: 'done', lines: 12, logged: 8, asked: 1 })
    vi.mocked(discardDiaryImport).mockResolvedValue(NONE)
    renderImport()

    expect(await screen.findByText('Logged 8 watches.')).toBeTruthy()
    expect(screen.getByText(/1 question is waiting for you in/)).toBeTruthy()
    expect(screen.getByRole('link', { name: 'Needs you' }).getAttribute('href')).toBe('/needs-you')
    fireEvent.click(screen.getByRole('button', { name: 'Done' }))
    expect(await screen.findByRole('button', { name: 'Choose your export' })).toBeTruthy()
  })

  it('says a failure in the words the API gives, and offers the upload again', async () => {
    shows({ state: 'failed', problem: 'The import stopped part-way.' })
    renderImport()

    expect((await screen.findByRole('alert')).textContent).toBe('The import stopped part-way.')
    expect(screen.getByRole('button', { name: 'Choose your export' })).toBeTruthy()
  })

  it('lets a plan being made be cancelled', async () => {
    shows({ state: 'planning', lines: 400, filmsMatched: 120 })
    vi.mocked(discardDiaryImport).mockResolvedValue(NONE)
    renderImport()

    expect(await screen.findByText(/400 entries, 120 films matched so far/)).toBeTruthy()
    fireEvent.click(screen.getByRole('button', { name: 'Cancel' }))
    await waitFor(() => expect(discardDiaryImport).toHaveBeenCalled())
  })
})
