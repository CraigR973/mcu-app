// @vitest-environment happy-dom
import { cleanup, render, screen } from '@testing-library/react'
import { MemoryRouter, Route, Routes } from 'react-router'
import { afterEach, describe, expect, it, vi } from 'vitest'

const auth = vi.hoisted(() => ({ role: 'viewer' as 'admin' | 'viewer' | 'member' }))
vi.mock('@/context/auth', () => ({
  useAuth: () => ({
    profile: { id: '3f2504e0-4f89-41d3-9a0c-0305e82c3001', displayName: 'Sam', role: auth.role, hasPin: true, onboardingCompleted: true },
    isLoading: false,
    isAuthenticated: true,
    isSessionUnavailable: false,
    refresh: vi.fn(),
  }),
}))

import ProtectedRoute from './ProtectedRoute'

function visit(role: 'admin' | 'full') {
  render(
    <MemoryRouter initialEntries={['/collection/add']}>
      <Routes>
        <Route path="/collection/add" element={<ProtectedRoute role={role}><h1>Add a disc</h1></ProtectedRoute>} />
        <Route path="/unauthorized" element={<h1>Unauthorised</h1>} />
      </Routes>
    </MemoryRouter>,
  )
}

afterEach(() => {
  cleanup()
  auth.role = 'viewer'
})

describe('a page a member cannot use (AJ1, #411)', () => {
  it('opens for the admin and for Mark’s role, and sends a member to Unauthorised', () => {
    for (const role of ['admin', 'viewer'] as const) {
      auth.role = role
      visit('full')
      expect(screen.getByRole('heading', { name: 'Add a disc' })).not.toBeNull()
      cleanup()
    }
    auth.role = 'member'
    visit('full')
    expect(screen.getByRole('heading', { name: 'Unauthorised' })).not.toBeNull()
    expect(screen.queryByRole('heading', { name: 'Add a disc' })).toBeNull()
  })

  it('keeps the admin’s pages the admin’s', () => {
    for (const role of ['viewer', 'member'] as const) {
      auth.role = role
      visit('admin')
      expect(screen.getByRole('heading', { name: 'Unauthorised' })).not.toBeNull()
      cleanup()
    }
    auth.role = 'admin'
    visit('admin')
    expect(screen.getByRole('heading', { name: 'Add a disc' })).not.toBeNull()
  })
})
