// @vitest-environment happy-dom
import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import { MemoryRouter, Route, Routes } from 'react-router'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { ThemeProvider } from '@/context/theme'
import { ApiError } from '@/lib/api'

const mocks = vi.hoisted(() => ({
  profile: null as { displayName: string } | null,
  signOut: vi.fn(),
  refresh: vi.fn(),
  check: vi.fn(),
  complete: vi.fn(),
  storeTokens: vi.fn(),
}))
vi.mock('@/context/auth', () => ({
  useAuth: () => ({
    profile: mocks.profile,
    isLoading: false,
    isAuthenticated: mocks.profile !== null,
    isSessionUnavailable: false,
    signOut: mocks.signOut,
    refresh: mocks.refresh,
  }),
}))
vi.mock('@/lib/people-api', () => ({
  checkSetupLink: mocks.check,
  completeSetup: mocks.complete,
}))
vi.mock('@/lib/auth-tokens', async (importOriginal) => ({
  ...(await importOriginal<typeof import('@/lib/auth-tokens')>()),
  storeTokens: mocks.storeTokens,
}))

import SetupPage from './SetupPage'

const REFUSAL = "This setup link doesn't work. Ask for a new one."
const TOKENS = { accessToken: 'a', refreshToken: 'r', tokenType: 'bearer', expiresIn: 86400 }

function openLink(fragment: string) {
  window.history.replaceState(null, '', `/setup${fragment}`)
  render(
    <ThemeProvider>
      <MemoryRouter initialEntries={['/setup']}>
        <Routes>
          <Route path="/setup" element={<SetupPage />} />
          <Route path="/welcome" element={<p>The setup wizard</p>} />
        </Routes>
      </MemoryRouter>
    </ThemeProvider>,
  )
}

function choose(pin: string, again: string = pin) {
  fireEvent.change(screen.getByLabelText('Choose a PIN'), { target: { value: pin } })
  fireEvent.change(screen.getByLabelText('Same PIN again'), { target: { value: again } })
  fireEvent.click(screen.getByRole('button', { name: 'Set my PIN' }))
}

beforeEach(() => {
  mocks.profile = null
  for (const mock of [mocks.signOut, mocks.refresh, mocks.check, mocks.complete, mocks.storeTokens]) mock.mockReset()
  mocks.check.mockResolvedValue({ displayName: 'Alex' })
  mocks.complete.mockResolvedValue(TOKENS)
  mocks.refresh.mockResolvedValue(undefined)
})

afterEach(() => {
  cleanup()
})

describe('a one-time setup link — AJ3', () => {
  it('names whose account it is, sets the PIN, signs them in and opens the wizard', async () => {
    openLink('#the-token')
    expect(await screen.findByRole('heading', { name: 'Welcome, Alex' })).not.toBeNull()
    expect(mocks.check).toHaveBeenCalledWith('the-token')
    // Out of the address bar, so the token is in no history entry.
    expect(window.location.hash).toBe('')

    choose('6283')

    expect(await screen.findByText('The setup wizard')).not.toBeNull()
    expect(mocks.complete).toHaveBeenCalledWith('the-token', '6283')
    expect(mocks.storeTokens).toHaveBeenCalledWith('a', 'r')
    expect(mocks.refresh).toHaveBeenCalled()
  })

  it("gives a link that does not work the API's one sentence", async () => {
    mocks.check.mockRejectedValue(new ApiError(REFUSAL, 400, REFUSAL))
    openLink('#spent')
    expect(await screen.findByRole('heading', { name: 'This link doesn’t work' })).not.toBeNull()
    expect(screen.getByText(REFUSAL)).not.toBeNull()
    expect(screen.queryByLabelText('Choose a PIN')).toBeNull()
  })

  it('refuses a link with no token in the same words, without asking the API', async () => {
    openLink('')
    expect(screen.getByText(REFUSAL)).not.toBeNull()
    expect(mocks.check).not.toHaveBeenCalled()
  })

  it('refuses the link when it is spent between the check and the PIN', async () => {
    mocks.complete.mockRejectedValue(new ApiError(REFUSAL, 400, REFUSAL))
    openLink('#raced')
    await screen.findByRole('heading', { name: 'Welcome, Alex' })
    choose('6283')
    expect(await screen.findByText(REFUSAL)).not.toBeNull()
    expect(mocks.storeTokens).not.toHaveBeenCalled()
  })

  it('catches two different PINs before sending either', async () => {
    openLink('#the-token')
    await screen.findByRole('heading', { name: 'Welcome, Alex' })
    choose('6283', '6284')
    expect(screen.getByRole('alert').textContent).toBe('The two PINs are not the same.')
    expect(mocks.complete).not.toHaveBeenCalled()
  })

  it("says a PIN rule's refusal in the rule's own words", async () => {
    mocks.complete.mockRejectedValue(
      new ApiError('HTTP 422', 422, [{ msg: 'Value error, PIN is too common — choose another' }]),
    )
    openLink('#the-token')
    await screen.findByRole('heading', { name: 'Welcome, Alex' })
    choose('1111')
    expect((await screen.findByRole('alert')).textContent).toBe('PIN is too common — choose another')
    // The link still works, so the form stays for another try.
    expect(screen.getByLabelText('Choose a PIN')).not.toBeNull()
  })

  it('has someone already signed in on this device sign out first', async () => {
    mocks.profile = { displayName: 'Craig' }
    openLink('#the-token')
    expect(await screen.findByRole('heading', { name: 'Sign out first' })).not.toBeNull()
    expect(screen.getByText(/sets up Alex’s account, and Craig is signed in/)).not.toBeNull()
    expect(screen.queryByLabelText('Choose a PIN')).toBeNull()
    fireEvent.click(screen.getByRole('button', { name: 'Sign out and continue' }))
    await waitFor(() => expect(mocks.signOut).toHaveBeenCalled())
  })

  it('offers another try when the archive cannot be reached', async () => {
    mocks.check.mockRejectedValueOnce(new TypeError('Failed to fetch'))
    openLink('#the-token')
    fireEvent.click(await screen.findByRole('button', { name: 'Try again' }))
    expect(await screen.findByRole('heading', { name: 'Welcome, Alex' })).not.toBeNull()
    expect(mocks.check).toHaveBeenCalledTimes(2)
  })
})
