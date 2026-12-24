import { randomUUID } from 'node:crypto'
import type { BrowserContext, Page } from '@playwright/test'
import { pushesTo, registerDevice, type Device } from '../support/push.ts'
import { test as base, expect } from '../support/test.ts'

const sql = (value: unknown) => `'${String(value).replaceAll("'", "''")}'`
const json = (value: unknown) => `${sql(JSON.stringify(value))}::jsonb`

/** A TMDB id no other case uses. */
const TMDB = 9_300_041
const TITLE = 'AN1 Ticket Night'
const KEY = `tmdb-${TMDB}`
const BOOKING = 'https://www.odeon.co.uk/ticketing/seat-picker/?showtimeId=an1'

type Fixture = { showing: string; markId: string }

// AN1 (#430): one showing tomorrow at 20:10 at ODEON Glasgow Quay, with a current listing behind it
// so Check tickets shows. Craig proposes a trip to Mark, who is going. Rows go only into the
// harness's disposable Postgres; every screen reads them through the real API.
const test = base.extend<{ cinema: Fixture }>({
  cinema: async ({ db, api }, use) => {
    const label = `an1-e2e:${randomUUID()}`
    const parts = new Intl.DateTimeFormat('en-GB', { timeZone: 'Europe/London', year: 'numeric', month: '2-digit', day: '2-digit' }).formatToParts()
    const part = (type: Intl.DateTimeFormatPartTypes) => parts.find(item => item.type === type)?.value
    const today = `${part('year')}-${part('month')}-${part('day')}`
    const day = new Date(Date.parse(`${today}T12:00:00Z`) + 86400000).toISOString().slice(0, 10)
    const enabled = db.scalar(`SELECT json_object_agg(slug, collection_enabled)::text FROM cinema_venues`)
    const venue = JSON.parse(db.scalar("SELECT json_build_object('id',id,'source',source)::text FROM cinema_venues WHERE slug='odeon-glasgow-quay'")) as { id: string; source: string }
    db.sql(`UPDATE cinema_venues SET collection_enabled=true WHERE slug='odeon-glasgow-quay';
      INSERT INTO cinema_coverage (id,venue_id,local_date,status,observed,complete,last_attempt_utc,last_success_utc,source_update_label)
      SELECT gen_random_uuid(), ${sql(venue.id)}, d::date, 'healthy', true, true, now() AT TIME ZONE 'utc', now() AT TIME ZONE 'utc', ${sql(label)}
      FROM generate_series(${sql(today)}::date, ${sql(today)}::date + 13, interval '1 day') d ON CONFLICT (venue_id, local_date) DO NOTHING`)
    const film = randomUUID()
    db.sql(`INSERT INTO cinema_films (id,source,source_key,title,identity_status,evidence,original_year)
      VALUES (${sql(film)},${sql(venue.source)},${sql(label)},${sql(TITLE)},'verified',${json({ tmdbId: TMDB, posterPath: '/an1-ticket.jpg', year: 2026 })},2026)`)
    const showing = randomUUID()
    const starts = `${day}T20:10:00`
    db.sql(`INSERT INTO cinema_screenings (id,venue_id,film_id,source_key,identity_strength,local_date,source_local_start,starts_utc,formats,booking_url,release_category,category_evidence,confirmation,last_seen_utc)
      VALUES (${sql(showing)},${sql(venue.id)},${sql(film)},${sql(`${label}:${showing}`)},'opaque',${sql(day)},${sql(starts)},${sql(starts)},${json(['Format.Projection.Digital'])},${sql(BOOKING)},'newRelease',${json({ run: 'firstRun', runReason: 'first run' })},'confirmed',now() AT TIME ZONE 'utc')`)
    const markId = db.scalar("SELECT id FROM profiles WHERE display_name='Mark'")
    // Both hear about trips as they happen: no digest, no quiet hours.
    const kept: Record<string, Record<string, unknown>> = {}
    for (const person of ['Craig', 'Mark'] as const) {
      const who = await api(person)
      kept[person] = await who.get<Record<string, unknown>>('/notifications/preferences')
      await who.put('/notifications/preferences', { movieNightEnabled: true, digestMode: false, clearQuietHours: true })
    }
    try {
      await use({ showing, markId })
    } finally {
      for (const person of ['Craig', 'Mark'] as const) {
        const old = kept[person]
        await (await api(person)).put('/notifications/preferences', {
          movieNightEnabled: old.movieNightEnabled, digestMode: old.digestMode,
          ...(old.quietHoursStart ? { quietHoursStart: old.quietHoursStart, quietHoursEnd: old.quietHoursEnd } : { clearQuietHours: true }),
        })
      }
      db.sql(`DELETE FROM cinema_trips WHERE film_key=${sql(KEY)}; DELETE FROM cinema_films WHERE source_key=${sql(label)};
        DELETE FROM cinema_coverage WHERE source_update_label=${sql(label)};
        UPDATE cinema_venues v SET collection_enabled=(${sql(enabled)}::json->>v.slug)::boolean`)
    }
  },
})

type SignedIn = (person: 'Craig' | 'Mark') => Promise<{ context: BrowserContext; page: Page }>

/** A phone at 390 × 844. The cinema's own booking page is answered here, never fetched. */
async function phone(signedIn: SignedIn, person: 'Craig' | 'Mark'): Promise<{ context: BrowserContext; page: Page }> {
  const session = await signedIn(person)
  await session.page.setViewportSize({ width: 390, height: 844 })
  await session.context.route('https://www.odeon.co.uk/**', route => route.fulfill({ contentType: 'text/html', body: '<title>ODEON</title>' }))
  await session.context.route('https://image.tmdb.org/t/p/**', route => route.fulfill({
    contentType: 'image/svg+xml', body: '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 200 300"><rect width="200" height="300" fill="#345"/></svg>',
  }))
  return session
}

const noSidewaysScroll = (page: Page) => page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)

/** The one push to this device with this title, once it has arrived. */
async function pushed(device: Device, title: string) {
  await expect.poll(() => pushesTo(device).map(p => p.title), { message: `a push "${title}"` }).toContain(title)
  const found = pushesTo(device).filter(p => p.title === title)
  expect(found).toHaveLength(1)
  return found[0]
}

test('Mark, asked and going, books his own ticket; Craig, organising, books the rest, then takes it back — 390 × 844', async ({ signedIn, api, cinema }, testInfo) => {
  const shot = async (page: Page, name: string) => {
    expect(await noSidewaysScroll(page)).toBe(true)
    await page.screenshot({ path: testInfo.outputPath(`an1-${name}-390.png`), fullPage: true })
  }
  const craigPhone = await registerDevice(await api('Craig'), 'an1-craig')
  const markPhone = await registerDevice(await api('Mark'), 'an1-mark')
  const trip = await (await api('Craig')).post<{ id: string; revision: number }>('/cinema-trips', {
    clientRequestId: randomUUID(), filmKey: KEY, showingId: cinema.showing, inviteeIds: [cinema.markId],
  })
  await (await api('Mark')).put(`/cinema-trips/${trip.id}/reply`, { revision: trip.revision, reply: 'going' })
  const tripPath = `/movie-night/trips/${trip.id}`

  // Mark, who was asked, taps Check tickets; back on the trip, it asks whether he booked.
  const mark = await phone(signedIn, 'Mark')
  await mark.page.goto(tripPath)
  const tickets = mark.page.getByRole('group', { name: 'Tickets' })
  await expect(tickets).toContainText('Tickets: not booked yet')
  await expect(mark.page.getByRole('region', { name: 'Did you book?' })).toHaveCount(0)
  const opened = mark.context.waitForEvent('page')
  await mark.page.getByRole('link', { name: 'Check tickets at ODEON Glasgow Quay' }).click()
  await (await opened).close()
  const asked = mark.page.getByRole('region', { name: 'Did you book?' })
  await expect(asked).toBeVisible()
  await expect(asked.getByRole('button')).toHaveText(['For everyone going', 'Just mine', 'Not yet'])
  await expect(asked).toBeInViewport()
  await shot(mark.page, 'mark-did-you-book')
  await asked.getByRole('button', { name: 'Just mine' }).click()
  await expect(asked).toHaveCount(0)
  await expect(tickets).toContainText('Tickets: Craig: not yet · You have a ticket')
  await shot(mark.page, 'mark-booked-mine')
  // Craig is told once; Mark, who said it, is told nothing.
  const told = await pushed(craigPhone, `Mark booked a ticket for ${TITLE}`)
  expect(told.url).toBe(tripPath)
  expect(pushesTo(markPhone).filter(p => p.title?.includes('booked'))).toHaveLength(0)

  // Craig, organising, sees it and books for everyone going: that is himself, as Mark has his.
  const craig = await phone(signedIn, 'Craig')
  await craig.page.goto(tripPath)
  const line = craig.page.getByRole('group', { name: 'Tickets' })
  await expect(line).toContainText('Tickets: You: not yet · Mark has a ticket')
  await expect(line.getByRole('button', { name: 'I booked just mine' })).toBeVisible()
  await shot(craig.page, 'craig-one-booked')
  await line.getByRole('button', { name: 'I booked for everyone going' }).click()
  await expect(line).toContainText('Tickets: You have a ticket · Mark has a ticket')
  await expect(line.getByRole('button', { name: /I booked/ })).toHaveCount(0)
  // Everyone going has one: Check tickets is now a plain link, and stays.
  const link = craig.page.getByRole('link', { name: 'Check tickets at ODEON Glasgow Quay' })
  await expect(link).toBeVisible()
  await expect(link).not.toHaveClass(/bg-primary/)
  await shot(craig.page, 'craig-all-booked')
  await pushed(markPhone, `Craig booked the tickets for ${TITLE}`)

  // Home's next-trip card (the trip is tomorrow, so it has the top slot, AR1 #449) and Movie
  // night's At the cinema, where the trips are since AR1, say so, for Mark.
  await mark.page.goto('/')
  await expect(mark.page.getByRole('link', { name: new RegExp(`^Next cinema trip: ${TITLE}`) })).toHaveAccessibleDescription('Tickets booked')
  await shot(mark.page, 'mark-home')
  await mark.page.goto('/movie-night/cinema')
  await expect(mark.page.getByRole('link', { name: new RegExp(`^${TITLE},`) })).toHaveAccessibleDescription('Tickets booked')

  // Craig takes his back: exactly his answer, Mark's stays.
  await line.getByRole('button', { name: 'Undo: booked for everyone' }).click()
  await expect(line).toContainText('Tickets: You: not yet · Mark has a ticket')
  // Calling it off warns first: Mark still has a ticket for this time.
  await craig.page.getByRole('button', { name: 'Cancel trip' }).click()
  await expect(craig.page.getByText('Mark has booked tickets. Cancelling the trip does not cancel them.')).toBeVisible()
  await craig.page.getByRole('button', { name: 'Keep it' }).click()
  await shot(craig.page, 'craig-after-undo')
})
