// @vitest-environment happy-dom
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { cleanup, render, screen } from '@testing-library/react'
import { afterEach, expect, it, vi } from 'vitest'

/** AJ2 (#411): a person's settings offer only the pushes they can be sent. */
const api = vi.hoisted(() => ({
  current: {
    dealsEnabled: true, saleEventsEnabled: true, releasesEnabled: true, loansEnabled: true,
    movieNightEnabled: true, collectionAdditionsEnabled: true, cinemasEnabled: true, cinemasOlderOnly: false,
    dealsWantedOnly: false, digestMode: false, digestHourLocal: 9, quietHoursStart: null, quietHoursEnd: null,
    quietHoursTimezone: 'Europe/London', receives: undefined as string[] | undefined,
  },
}))
vi.mock('@/lib/api', async original => ({
  ...(await original<typeof import('@/lib/api')>()),
  fetchNotificationPreferences: () => Promise.resolve(api.current),
  updateNotificationPreferences: () => Promise.resolve(api.current),
}))
const { PreferencesSection } = await import('./NotificationSettingsPage')
afterEach(() => { cleanup(); vi.clearAllMocks() })
function show() {
  render(<QueryClientProvider client={new QueryClient({ defaultOptions: { queries: { retry: false } } })}><PreferencesSection /></QueryClientProvider>)
}

it("offers a member no money switches and words their loans as their own", async () => {
  api.current.receives = ['loans', 'movie_night', 'cinemas']
  show()

  expect(await screen.findByRole('switch', { name: 'Loans' })).toBeTruthy()
  expect(screen.getByText('A disc you borrowed is past its due date.')).toBeTruthy()
  expect(screen.getByRole('switch', { name: 'Movie night' })).toBeTruthy()
  expect(screen.getByRole('switch', { name: 'Cinemas' })).toBeTruthy()
  for (const name of ['Deals', 'Sale seasons', 'Upcoming releases', 'Wanted list only', "Mark's additions"]) {
    expect(screen.queryByRole('switch', { name })).toBeNull()
  }
})

it('offers full access the money switches, and the admin the additions', async () => {
  api.current.receives = ['deals', 'sale_events', 'releases', 'loans', 'movie_night', 'collection_additions', 'cinemas']
  show()

  expect(await screen.findByRole('switch', { name: 'Deals' })).toBeTruthy()
  expect(screen.getByRole('switch', { name: 'Wanted list only' })).toBeTruthy()
  expect(screen.getByRole('switch', { name: "Mark's additions" })).toBeTruthy()
  expect(screen.getByText('Someone asks to borrow a disc, or a loan is past its due date.')).toBeTruthy()
})

it('offers everything when an older API sends no list, as before', async () => {
  api.current.receives = undefined
  show()

  expect(await screen.findByRole('switch', { name: 'Deals' })).toBeTruthy()
  expect(screen.getByRole('switch', { name: 'Sale seasons' })).toBeTruthy()
})
