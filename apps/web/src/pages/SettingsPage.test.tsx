// @vitest-environment happy-dom
import { cleanup, render, screen } from '@testing-library/react'
import { MemoryRouter } from 'react-router'
import { afterEach, describe, expect, it, vi } from 'vitest'

// The four panels each read the API; this file is about the tabs around them.
vi.mock('@/components/settings/EbayAccountPanel', () => ({ EbayAccountPanel: () => <p>The eBay panel</p> }))
vi.mock('@/components/settings/WatchHistoryPanel', () => ({ WatchHistoryPanel: () => <p>The history panel</p> }))
vi.mock('./NotificationSettingsPage', () => ({ NotificationSettings: () => <p>The notifications panel</p> }))
vi.mock('./AiSettingsPage', () => ({ AiSettings: () => <p>The assistant panel</p> }))

// Rendered as the app renders it, inside a signed-in session: full access unless a case says
// otherwise (AJ1, #411).
const auth = vi.hoisted(() => ({ role: 'viewer' as 'admin' | 'viewer' | 'member' }))
vi.mock('@/context/auth', () => ({
  useAuth: () => ({
    profile: { id: '3f2504e0-4f89-41d3-9a0c-0305e82c3001', displayName: 'Mark', role: auth.role, hasPin: true, onboardingCompleted: true },
  }),
}))

import SettingsPage from './SettingsPage'

afterEach(() => {
  cleanup()
  vi.restoreAllMocks()
  auth.role = 'viewer'
})

describe('Settings — Batch T8b', () => {
  it("opens on the tab a link names, eBay's included, and brings it into view on a phone", () => {
    const scrolled: Element[] = []
    vi.spyOn(Element.prototype, 'scrollIntoView').mockImplementation(function (this: Element) {
      scrolled.push(this)
    })
    render(
      <MemoryRouter initialEntries={['/settings?tab=ebay']}>
        <SettingsPage />
      </MemoryRouter>,
    )

    const tab = screen.getByRole('tab', { name: 'eBay' })
    expect(tab.getAttribute('aria-selected')).toBe('true')
    expect(screen.getByText('The eBay panel')).not.toBeNull()
    expect(scrolled).toContain(tab)
  })

  it('gives a member their alerts and watch history, and neither eBay nor the assistant’s limits (AJ1)', () => {
    vi.spyOn(Element.prototype, 'scrollIntoView').mockImplementation(() => undefined)
    auth.role = 'member'
    render(
      <MemoryRouter initialEntries={['/settings?tab=ebay']}>
        <SettingsPage />
      </MemoryRouter>,
    )

    expect(screen.getAllByRole('tab').map((tab) => tab.textContent)).toEqual(['Notifications', 'Watch history'])
    expect(screen.getByRole('tab', { name: 'Notifications' }).getAttribute('aria-selected')).toBe('true')
    expect(screen.getByText('The notifications panel')).not.toBeNull()
    expect(screen.queryByText('The eBay panel')).toBeNull()
    expect(screen.queryByText('The assistant panel')).toBeNull()
  })
})
