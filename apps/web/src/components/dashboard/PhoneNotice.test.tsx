// @vitest-environment happy-dom
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { cleanup, render, screen } from '@testing-library/react'
import { MemoryRouter } from 'react-router'
import { afterEach, describe, expect, it, vi } from 'vitest'

/** Who is signed in: a member unless a case says otherwise (AK2). */
const auth = vi.hoisted(() => ({ role: 'member' as 'admin' | 'viewer' | 'member' }))
vi.mock('@/context/auth', () => ({
  useAuth: () => ({ profile: { id: 'p', displayName: 'Sam', role: auth.role, hasPin: true, onboardingCompleted: true } }),
}))

const api = vi.hoisted(() => ({ fetchOwnAttention: vi.fn() }))
vi.mock('@/lib/api', () => api)

import { PhoneNotice } from './PhoneNotice'

function renderNotice(notifications: 'noDevice' | 'undelivered' | null) {
  api.fetchOwnAttention.mockResolvedValue({ notifications })
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } })
  render(
    <QueryClientProvider client={client}>
      <MemoryRouter>
        <PhoneNotice />
      </MemoryRouter>
    </QueryClientProvider>,
  )
}

afterEach(() => {
  cleanup()
  vi.clearAllMocks()
  auth.role = 'member'
})

describe('PhoneNotice, worded by access — AK2', () => {
  it('names only what reaches a member when their phone gets nothing, the morning reminder first (AS5)', async () => {
    renderNotice('noDevice')

    expect(await screen.findByText(/^Your morning reminder, cinema trips, loans and movie nights will not reach you\./)).not.toBeNull()
    expect(screen.queryByText(/finds/)).toBeNull()
  })

  it.each(['admin', 'viewer'] as const)('names finds too for %s, after the morning reminder', async (role) => {
    auth.role = role
    renderNotice('noDevice')

    expect(await screen.findByText(/^Your morning reminder, cinema trips, loans and finds will not reach you\./)).not.toBeNull()
  })

  it('says the same of notices that did not arrive, whoever is signed in', async () => {
    renderNotice('undelivered')

    expect(await screen.findByText(/^None sent in the last three days arrived\./)).not.toBeNull()
  })
})
