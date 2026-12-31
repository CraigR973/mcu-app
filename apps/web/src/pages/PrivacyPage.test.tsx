// @vitest-environment happy-dom
import { cleanup, render, screen } from '@testing-library/react'
import { MemoryRouter } from 'react-router'
import { afterEach, describe, expect, it } from 'vitest'

import PrivacyPage from './PrivacyPage'

afterEach(cleanup)

describe('The privacy page eBay links to — Batch T8b', () => {
  it('says what Connect eBay keeps, who sees it, and how it ends', () => {
    render(
      <MemoryRouter>
        <PrivacyPage />
      </MemoryRouter>,
    )

    expect(screen.getByRole('heading', { level: 1, name: 'Privacy' })).not.toBeNull()
    expect(screen.getByText(/never sees or stores your eBay password/)).not.toBeNull()
    expect(screen.getByText(/Only you see your eBay lists in the app/)).not.toBeNull()
    expect(screen.getByText(/does not buy, bid, sell, message or change anything on eBay/)).not.toBeNull()
    expect(screen.getByText(/deletes its copy of your eBay sign-in/)).not.toBeNull()
  })

  it('says everyone using the app sees what you watched and your ratings (AS5, decision 1)', () => {
    render(
      <MemoryRouter>
        <PrivacyPage />
      </MemoryRouter>,
    )

    expect(screen.getByRole('heading', { name: 'Your watch history' })).not.toBeNull()
    expect(screen.getByText(/^Everyone using the app sees what you watched and your ratings\. Your page shows/)).not.toBeNull()
  })

  it('tells a member what is kept, who sees it, where it goes and how to leave (AS6, PV59-03)', () => {
    render(
      <MemoryRouter>
        <PrivacyPage />
      </MemoryRouter>,
    )

    for (const name of ['What the app keeps about you', 'Who sees it', 'Where it goes', 'Leaving']) {
      expect(screen.getByRole('heading', { name })).not.toBeNull()
    }
    // Where it goes: Anthropic for assistant questions, and the weekly copy (decision 3 of #452).
    expect(screen.getByText(/go to Anthropic, the company whose model answers them/)).not.toBeNull()
    expect(screen.getByText(/listed on the app’s public code repository\. The newest 8 of them are kept, with up to 3 more the admin made by hand before a change, and none for more than 90 days\./)).not.toBeNull()
    // How to leave, and that copies age out with the backups.
    expect(screen.getByText(/“Remove and erase” deletes your account/)).not.toBeNull()
    expect(screen.getByText(/Backup copies age out/)).not.toBeNull()
    expect(screen.getByText(/90 days at the latest/)).not.toBeNull()
  })

  it('says who sees a watchlist, and that you can leave one (AV2, #479)', () => {
    render(
      <MemoryRouter>
        <PrivacyPage />
      </MemoryRouter>,
    )

    expect(screen.getByText(/^Only the people on a watchlist see it, its films and who upvoted them/).textContent).toContain('You can leave a watchlist whenever you like')
  })
})
