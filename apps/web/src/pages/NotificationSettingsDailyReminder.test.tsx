// @vitest-environment happy-dom
// AQ1 (#444): the "Daily reminder" switch, on by default, for everyone.
import { notificationPreferenceSchema } from '@mcu/shared'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import { afterEach, expect, it, vi } from 'vitest'

const answer = {
  dealsEnabled: true, saleEventsEnabled: true, releasesEnabled: true, loansEnabled: true,
  movieNightEnabled: true, collectionAdditionsEnabled: true, cinemasEnabled: true, cinemasOlderOnly: false,
  dailyReminderEnabled: true as boolean | undefined,
  digestMode: false, digestHourLocal: 9, quietHoursStart: null, quietHoursEnd: null, quietHoursTimezone: 'Europe/London',
  receives: ['loans', 'movie_night', 'cinemas', 'daily_reminder'] as string[] | undefined,
}
const api = vi.hoisted(() => ({ current: {} as Record<string, unknown>, save: vi.fn() }))
vi.mock('@/lib/api', async original => ({
  ...(await original<typeof import('@/lib/api')>()),
  fetchNotificationPreferences: () => Promise.resolve(api.current),
  updateNotificationPreferences: (input: Record<string, unknown>) => {
    api.save(input)
    api.current = { ...api.current, ...input }
    return Promise.resolve(api.current)
  },
}))
const { PreferencesSection } = await import('./NotificationSettingsPage')
afterEach(() => { cleanup(); vi.clearAllMocks() })
function show(current: Record<string, unknown>) {
  api.current = current
  render(<QueryClientProvider client={new QueryClient({ defaultOptions: { queries: { retry: false } } })}><PreferencesSection /></QueryClientProvider>)
}

it('shows a member the switch, on, worded like the others', async () => {
  show({ ...answer })
  const daily = await screen.findByRole('switch', { name: 'Daily reminder' })
  expect(daily.getAttribute('aria-checked')).toBe('true')
  expect(screen.getByText('Each morning, when something in Needs you is yours to do.')).toBeTruthy()
})

it('saves it off, and leaves Loans on', async () => {
  show({ ...answer })
  fireEvent.click(await screen.findByRole('switch', { name: 'Daily reminder' }))
  await waitFor(() => expect(api.save).toHaveBeenCalledWith({ dailyReminderEnabled: false }))
  await waitFor(() => expect(screen.getByRole('switch', { name: 'Daily reminder' }).getAttribute('aria-checked')).toBe('false'))
  expect(screen.getByRole('switch', { name: 'Loans' }).getAttribute('aria-checked')).toBe('true')
})

it('says it is unavailable, and saves nothing, when the API is a deploy behind', async () => {
  show({ ...answer, dailyReminderEnabled: undefined, receives: undefined })
  await screen.findByText('Daily reminder')
  expect(screen.queryByRole('switch', { name: 'Daily reminder' })).toBeNull()
  expect(screen.getAllByText('Unavailable — refresh settings').length).toBe(1)
  expect(api.save).not.toHaveBeenCalled()
})

it('parses the API answer through the shared schema, with the field and without it', () => {
  expect(notificationPreferenceSchema.parse(answer).dailyReminderEnabled).toBe(true)
  expect(notificationPreferenceSchema.parse({ ...answer, dailyReminderEnabled: false }).dailyReminderEnabled).toBe(false)
  const older: Record<string, unknown> = { ...answer }
  delete older.dailyReminderEnabled
  expect(notificationPreferenceSchema.parse(older).dailyReminderEnabled).toBeUndefined()
  expect(() => notificationPreferenceSchema.parse({ ...answer, dailyReminderEnabled: 'yes' })).toThrow()
})
