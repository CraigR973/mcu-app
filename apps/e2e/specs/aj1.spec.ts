import { randomUUID } from 'node:crypto'
import { posters } from '../support/cinema-view.ts'
import { registerDevice } from '../support/push.ts'
import { test as base, expect } from '../support/test.ts'

const sql = (value: unknown) => `'${String(value).replaceAll("'", "''")}'`
const json = (value: unknown) => `${sql(JSON.stringify(value))}::jsonb`

/** A TMDB id no other case uses, showing tomorrow at one cinema. */
const TMDB = 9_500_001
const TITLE = 'AJ1 The Third Seat'
const KEY = `tmdb-${String(TMDB)}`
const REFUSAL = "A member account can't change that. Ask someone with full access."

// AJ1 (#411): Sam, a member, seeded with a PIN by `seed_people.py`. A member starts movie nights
// and proposes cinema trips, but changes no discs. One showing tomorrow at Cineworld Glasgow
// Silverburn, linked to its TMDB film as AC3 links them; rows go only into the harness's
// disposable Postgres, and every page reads them through the real API.
const test = base.extend<{ showing: void }>({
  showing: async ({ db }, use) => {
    const label = `aj1-e2e:${randomUUID()}`
    const parts = new Intl.DateTimeFormat('en-GB', { timeZone: 'Europe/London', year: 'numeric', month: '2-digit', day: '2-digit' }).formatToParts()
    const part = (type: Intl.DateTimeFormatPartTypes) => parts.find(item => item.type === type)?.value
    const today = `${part('year')}-${part('month')}-${part('day')}`
    const day = new Date(Date.parse(`${today}T12:00:00Z`) + 86400000).toISOString().slice(0, 10)
    const venue = JSON.parse(db.scalar(`SELECT json_build_object('id',id,'source',source,'enabled',collection_enabled)::text FROM cinema_venues WHERE slug='cineworld-silverburn'`)) as { id: string; source: string; enabled: boolean }
    const film = randomUUID()
    try {
      db.sql(`UPDATE cinema_venues SET collection_enabled=true WHERE id=${sql(venue.id)};
        INSERT INTO cinema_coverage (id,venue_id,local_date,status,observed,complete,last_attempt_utc,last_success_utc,source_update_label)
        VALUES (gen_random_uuid(), ${sql(venue.id)}, ${sql(day)}, 'healthy', true, true, now() AT TIME ZONE 'utc', now() AT TIME ZONE 'utc', ${sql(label)})
        ON CONFLICT (venue_id, local_date) DO NOTHING;
        INSERT INTO cinema_films (id,source,source_key,title,identity_status,evidence,original_year)
        VALUES (${sql(film)},${sql(venue.source)},${sql(`${label}:film`)},${sql(TITLE)},'verified',${json({ tmdbId: TMDB, posterPath: '/aj1-seat.jpg', year: 2026 })},2026);
        INSERT INTO cinema_screenings (id,venue_id,film_id,source_key,identity_strength,local_date,source_local_start,starts_utc,formats,booking_url,release_category,category_evidence,confirmation,last_seen_utc)
        VALUES (gen_random_uuid(),${sql(venue.id)},${sql(film)},${sql(`${label}:1`)},'opaque',${sql(day)},${sql(`${day}T19:30:00`)},${sql(`${day}T19:30:00`)},'["Format.Projection.Digital"]'::jsonb,'https://web.cineworld.co.uk/order/showtimes/aj1','newRelease',${json({ run: 'firstRun', runReason: 'UK release 4 Dec 2026 · first run' })},'confirmed',now() AT TIME ZONE 'utc')`)
      await use()
    } finally {
      db.sql(`DELETE FROM cinema_trips WHERE film_key=${sql(KEY)}; DELETE FROM cinema_films WHERE source_key LIKE ${sql(`${label}:%`)};
        DELETE FROM cinema_coverage WHERE source_update_label=${sql(label)};
        UPDATE cinema_venues SET collection_enabled=${String(venue.enabled)} WHERE id=${sql(venue.id)}`)
    }
  },
})

test('AJ1 a member starts a movie night and proposes a cinema trip, is offered no Add a disc, and is refused a disc edit', async ({ signedIn, api, db, showing }, testInfo) => {
  void showing // its rows are the trip's film
  const { page } = await signedIn('Sam')
  await posters(page)

  // No Add a disc: not in the top bar at a desktop width, nor in the phone's bottom bar.
  await page.goto('/movies')
  await expect(page.getByRole('heading', { level: 1 })).toBeVisible()
  await expect(page.getByRole('link', { name: 'Add a disc' })).toHaveCount(0)
  await page.setViewportSize({ width: 375, height: 812 })
  const bar = page.getByRole('navigation', { name: 'Primary mobile navigation' })
  await expect(bar.getByRole('link')).toHaveText(['Home', 'Archive', 'Movie night'])
  await expect(page.getByRole('link', { name: 'Add a disc' })).toHaveCount(0)
  await page.screenshot({ path: testInfo.outputPath('aj1-member-archive-375.png') })
  // …and the page itself sends a member to Unauthorised.
  await page.goto('/collection/add')
  await expect(page).toHaveURL(/\/unauthorized$/)

  // A movie night, started by the member.
  await page.goto('/movie-night')
  await page.getByRole('button', { name: 'Plan a night' }).click()
  await page.getByRole('checkbox', { name: 'Craig' }).check()
  await page.getByRole('button', { name: 'Start and ask Craig' }).click()
  await expect(page).toHaveURL(/\/movie-night\/[0-9a-f-]{36}$/)
  const night = new URL(page.url()).pathname.split('/').pop() ?? ''

  // A cinema trip, proposed by the member to Mark, who has a phone to be told on (AL3).
  await registerDevice(await api('Mark'), 'aj1-mark')
  await page.goto(`/movie-night/cinema/${KEY}`)
  await expect(page.getByRole('heading', { level: 1, name: TITLE })).toBeVisible()
  await page.getByRole('button', { name: 'Propose a trip' }).click()
  const sheet = page.getByRole('dialog', { name: 'Propose a trip' })
  await sheet.getByRole('button', { name: /^19:30 at Cineworld Glasgow Silverburn, / }).click()
  await sheet.getByRole('checkbox', { name: 'Mark', exact: true }).check()
  await sheet.getByRole('button', { name: 'Ask Mark' }).click()
  await expect(page).toHaveURL(/\/movie-night\/trips\/[0-9a-f-]{36}$/)
  await expect(page.getByRole('region', { name: 'Who’s going' })).toContainText('1 going · 1 no reply yet')
  await page.screenshot({ path: testInfo.outputPath('aj1-member-trip-375.png') })

  // A direct call to edit or bin a disc is refused in one plain sentence, and the disc is as it was.
  const sam = await api('Sam')
  const disc = db.scalar("SELECT id FROM collection_items WHERE deleted_at IS NULL ORDER BY id LIMIT 1")
  const notes = db.scalar(`SELECT coalesce(notes, '') FROM collection_items WHERE id=${sql(disc)}`)
  const edit = await sam.call<{ detail: string }>('PUT', `/collection/${disc}`, { notes: 'Sam was here' }, [403])
  expect(edit.detail).toBe(REFUSAL)
  const bin = await sam.call<{ detail: string }>('DELETE', `/collection/${disc}`, undefined, [403])
  expect(bin.detail).toBe(REFUSAL)
  expect(db.scalar(`SELECT coalesce(notes, '') FROM collection_items WHERE id=${sql(disc)} AND deleted_at IS NULL`)).toBe(notes)

  await sam.post(`/movie-night/${night}/end`, {})
})
