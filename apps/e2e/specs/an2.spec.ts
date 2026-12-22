import { randomUUID } from 'node:crypto'
import type { BrowserContext, Page } from '@playwright/test'
import { test as base, expect } from '../support/test.ts'

const sql = (value: unknown) => `'${String(value).replaceAll("'", "''")}'`

/** A TMDB id no other case uses, and no film row has: answering makes one. */
const TMDB = 9_300_042
const TITLE = 'AN2 Trip Night'
const KEY = `tmdb-${TMDB}`

type Fixture = { trip: string; day: string }

// AN2 (#430): a trip that went ahead two days ago at 20:10 at ODEON Glasgow Quay, Craig's, with Mark
// going: asked of both whatever the hour now, since six the morning after has gone. The trip is
// written straight into the harness's disposable Postgres (nobody can propose a showing that has
// gone); every screen reads it through the real API.
const test = base.extend<{ cinema: Fixture }>({
  cinema: async ({ db }, use) => {
    const parts = new Intl.DateTimeFormat('en-GB', { timeZone: 'Europe/London', year: 'numeric', month: '2-digit', day: '2-digit' }).formatToParts()
    const part = (type: Intl.DateTimeFormatPartTypes) => parts.find(item => item.type === type)?.value
    const today = `${part('year')}-${part('month')}-${part('day')}`
    const day = new Date(Date.parse(`${today}T12:00:00Z`) - 2 * 86400000).toISOString().slice(0, 10)
    const craigId = db.scalar("SELECT id FROM profiles WHERE display_name='Craig'")
    const markId = db.scalar("SELECT id FROM profiles WHERE display_name='Mark'")
    const trip = randomUUID()
    // 20:10 in London, in UTC: an hour earlier in summer.
    const starts = db.scalar(`SELECT to_char(timezone('UTC', timezone('Europe/London', ${sql(`${day} 20:10`)}::timestamp)), 'YYYY-MM-DD HH24:MI')`)
    db.sql(`INSERT INTO cinema_trips (id,client_request_id,proposer_id,film_key,film_title,poster_path,venue_name,starts_utc)
        VALUES (${sql(trip)},${sql(randomUUID())},${sql(craigId)},${sql(KEY)},${sql(TITLE)},'/an2-trip.jpg','ODEON Glasgow Quay',${sql(starts)});
      INSERT INTO cinema_trip_invitees (id,trip_id,profile_id,reply,reply_revision,replied_at_utc)
        VALUES (${sql(randomUUID())},${sql(trip)},${sql(markId)},'going',1,now() AT TIME ZONE 'utc')`)
    try {
      await use({ trip, day })
    } finally {
      db.sql(`DELETE FROM cinema_trips WHERE film_key=${sql(KEY)};
        DELETE FROM watch_log WHERE movie_id IN (SELECT id FROM movies WHERE tmdb_id=${TMDB});
        DELETE FROM movies WHERE tmdb_id=${TMDB}`)
    }
  },
})

type SignedIn = (person: 'Craig' | 'Mark') => Promise<{ context: BrowserContext; page: Page }>

/** A phone at 390 × 844. TMDB's posters are answered here, never fetched. */
async function phone(signedIn: SignedIn, person: 'Craig' | 'Mark'): Promise<{ context: BrowserContext; page: Page }> {
  const session = await signedIn(person)
  await session.page.setViewportSize({ width: 390, height: 844 })
  await session.context.route('https://image.tmdb.org/t/p/**', route => route.fulfill({
    contentType: 'image/svg+xml', body: '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 200 300"><rect width="200" height="300" fill="#345"/></svg>',
  }))
  return session
}

const noSidewaysScroll = (page: Page) => page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)

test('the morning after a trip: Mark says just him on Home, Craig answers on the trip, then takes it back — 390 × 844', async ({ signedIn, db, cinema }, testInfo) => {
  const shot = async (page: Page, name: string) => {
    expect(await noSidewaysScroll(page)).toBe(true)
    await page.screenshot({ path: testInfo.outputPath(`an2-${name}-390.png`), fullPage: true })
  }
  const diary = (person: 'Craig' | 'Mark') => db.scalar(`SELECT coalesce(string_agg(w.watched_at::text || ':' || (w.deleted_at IS NULL)::text, ','), '')
    FROM watch_log w JOIN movies m ON m.id = w.movie_id JOIN profiles p ON p.id = w.user_id
    WHERE m.tmdb_id = ${TMDB} AND p.display_name = ${sql(person)}`)
  const asked = new RegExp(`^Did you watch ${TITLE} on `)

  // Mark, on Home: the trip asks, as a night would, and he answers for himself alone.
  const mark = await phone(signedIn, 'Mark')
  await mark.page.goto('/')
  const needsYou = mark.page.getByRole('region', { name: /Needs you/ })
  const row = needsYou.getByRole('listitem').filter({ hasText: asked })
  await expect(row).toBeVisible()
  await expect(row).toContainText('With Craig')
  await shot(mark.page, 'mark-home-asked')
  await row.getByRole('button', { name: 'Just me' }).click()
  await expect(needsYou.getByText('You saw it')).toBeVisible()
  await expect(needsYou.getByText(`What did you think of ${TITLE}?`)).toBeVisible()
  await shot(mark.page, 'mark-home-saw-it')
  expect(diary('Mark')).toBe(`${cinema.day}:true`)
  expect(diary('Craig')).toBe('')

  // Craig, on the trip's page: asked about himself alone now, in Home's words.
  const craig = await phone(signedIn, 'Craig')
  await craig.page.goto(`/movie-night/trips/${cinema.trip}`)
  const question = craig.page.getByRole('region', { name: new RegExp(`^Mark watched ${TITLE} on .*\\. Did you\\?$`) })
  await expect(question).toBeVisible()
  await expect(question.getByRole('button')).toHaveText(['Yes, log it', 'I didn’t'])
  await shot(craig.page, 'craig-trip-asked')
  await question.getByRole('button', { name: 'Yes, log it' }).click()
  const said = craig.page.getByRole('region', { name: 'After the showing' })
  await expect(said.getByText('You and Mark saw it')).toBeVisible()
  await shot(craig.page, 'craig-trip-saw-it')
  expect(diary('Craig')).toBe(`${cinema.day}:true`)

  // Undo takes back exactly Craig's answer: his viewing goes, Mark's stays, and he is asked again.
  await said.getByRole('button', { name: 'Undo' }).click()
  await expect(craig.page.getByRole('region', { name: new RegExp(`^Mark watched ${TITLE}`) })).toBeVisible()
  expect(diary('Craig')).toBe(`${cinema.day}:false`)
  expect(diary('Mark')).toBe(`${cinema.day}:true`)
  await shot(craig.page, 'craig-trip-undone')

  // Mark's Home asks nothing more.
  await mark.page.reload()
  await expect(mark.page.getByText(asked)).toHaveCount(0)
})
