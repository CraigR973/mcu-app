// @vitest-environment happy-dom
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import { MemoryRouter } from 'react-router'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import OnboardingPage from './OnboardingPage'

/** Who is setting up: a member unless a case says otherwise (AK2). */
const auth = vi.hoisted(() => ({ role: 'member' as 'admin' | 'viewer' | 'member' }))

vi.mock('@/context/auth', () => ({
  useAuth: () => ({
    profile: { id: 'robin', role: auth.role, displayName: 'Robin', onboardingCompleted: false },
    refresh: vi.fn(),
    signOut: vi.fn(),
  }),
}))
vi.mock('@/context/theme', () => ({ useTheme: () => ({ theme: 'dark', setTheme: vi.fn() }) }))
vi.mock('@/hooks/useMediaQuery', () => ({ useMediaQuery: () => false }))
vi.mock('@/hooks/usePwaInstall', () => ({ usePwaInstall: () => ({ state: 'unavailable', install: vi.fn() }) }))
vi.mock('@/hooks/usePushSubscription', () => ({
  usePushSubscription: () => ({
    state: 'unsupported',
    busy: false,
    error: null,
    suggestedLabel: 'This phone',
    subscribe: vi.fn(),
  }),
}))
vi.mock('@/components/settings/DiaryImport', () => ({
  DiaryImport: () => <p>The export upload</p>,
}))
vi.mock('@/lib/api', () => ({
  completeOnboarding: vi.fn(),
  fetchMovies: vi.fn(),
  fetchWatchHistoryStatus: vi.fn(),
  setLetterboxdUsername: vi.fn(),
}))

import { fetchWatchHistoryStatus, setLetterboxdUsername } from '@/lib/api'

/** A member's wizard: Welcome, Install, Alerts, Letterboxd, Theme, Tour, Done. */
const LETTERBOXD_STEP = 3

function renderWizard(step = 0) {
  localStorage.setItem('mcu:onboarding-step', String(step))
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } })
  return render(
    <QueryClientProvider client={client}>
      <MemoryRouter>
        <OnboardingPage />
      </MemoryRouter>
    </QueryClientProvider>,
  )
}

beforeEach(() => {
  vi.clearAllMocks()
  localStorage.clear()
  auth.role = 'member'
  vi.mocked(fetchWatchHistoryStatus).mockResolvedValue({
    letterboxdUsername: null,
    lastSync: null,
    watchCount: 0,
    readNothingUtc: null,
  })
})
afterEach(cleanup)

describe('the setup wizard — AJ4', () => {
  it('welcomes anyone, naming nobody', () => {
    renderWizard()

    expect(screen.getByText('Every film in the collection, each copy and where it sits on the shelf, is catalogued here.')).toBeTruthy()
    expect(document.body.textContent).not.toContain('Craig and Mark')
  })

  it.each(['member', 'viewer', 'admin'] as const)('tells %s that everyone sees what they watched, and calls it no one’s own (AS5)', (role) => {
    auth.role = role
    renderWizard()

    expect(screen.getByText('Everyone using the app sees what you watched and your ratings.')).toBeTruthy()
    expect(document.body.textContent).not.toContain('your own watch history')
  })

  it('links the welcome to what the app keeps, and how to leave (AS6, PV59-03)', () => {
    auth.role = 'member'
    renderWizard()

    const link = screen.getByRole('link', { name: 'What the app keeps about you, and how to leave' })
    expect(link.getAttribute('href')).toBe('/privacy')
  })

  it('says who sees the diary on the Letterboxd step, before a name is given (AS5)', () => {
    renderWizard(LETTERBOXD_STEP)

    expect(screen.getByText('Everyone using the app sees what you watched and your ratings.')).toBeTruthy()
  })

  it('asks about Letterboxd, and no moves on storing nothing', async () => {
    renderWizard(LETTERBOXD_STEP)

    expect(screen.getByRole('heading', { name: 'Do you log films on Letterboxd?' })).toBeTruthy()
    expect(screen.getByText('This step is always skippable.')).toBeTruthy()
    fireEvent.click(screen.getByRole('button', { name: 'No, skip this' }))

    expect(await screen.findByRole('heading', { name: 'Choose the room lighting' })).toBeTruthy()
    expect(setLetterboxdUsername).not.toHaveBeenCalled()
  })

  it('takes the username of someone who uses it, then offers the export', async () => {
    vi.mocked(setLetterboxdUsername).mockResolvedValue({
      letterboxdUsername: 'robin_watches',
      lastSync: null,
      watchCount: 0,
      readNothingUtc: null,
    })
    renderWizard(LETTERBOXD_STEP)

    fireEvent.click(screen.getByRole('button', { name: 'Yes, I use Letterboxd' }))
    fireEvent.change(screen.getByLabelText('Letterboxd username'), { target: { value: ' robin_watches ' } })
    fireEvent.click(screen.getByRole('button', { name: 'Save username' }))

    await waitFor(() => expect(setLetterboxdUsername).toHaveBeenCalled())
    expect(vi.mocked(setLetterboxdUsername).mock.calls[0][0]).toBe('robin_watches')
    expect(await screen.findByText('Syncing robin_watches each week.')).toBeTruthy()
    expect(screen.getByText('The export upload')).toBeTruthy()
  })

  it('offers the export at once to someone already synced', async () => {
    vi.mocked(fetchWatchHistoryStatus).mockResolvedValue({
      letterboxdUsername: 'robin_watches',
      lastSync: null,
      watchCount: 12,
      readNothingUtc: null,
    })
    renderWizard(LETTERBOXD_STEP)

    expect(await screen.findByText('Syncing robin_watches each week.')).toBeTruthy()
    expect(screen.getByText('The export upload')).toBeTruthy()
    expect(screen.queryByRole('button', { name: 'Yes, I use Letterboxd' })).toBeNull()
  })
})

/** Welcome, Install, Alerts: the third step for a member, and for full access short of admin. */
const ALERTS_STEP = 2

describe('the alerts step, worded by access — AK2', () => {
  it('promises a member only the alerts a member is sent', () => {
    renderWizard(ALERTS_STEP)

    expect(screen.getByText('Overdue loans, movie nights and cinema trips can reach this device. Every alert category remains adjustable later.')).toBeTruthy()
    expect(document.body.textContent).not.toMatch(/Price drops|sale seasons/i)
  })

  it('promises full access its price drops and sale seasons', () => {
    auth.role = 'viewer'
    renderWizard(ALERTS_STEP)

    expect(screen.getByText('Price drops, overdue loans and sale seasons can reach this device. Every alert category remains adjustable later.')).toBeTruthy()
  })
})
