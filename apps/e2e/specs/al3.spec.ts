import { randomUUID } from 'node:crypto'
import type { Page } from '@playwright/test'
import { pushesTo, registerDevice } from '../support/push.ts'
import { expect, test } from '../support/test.ts'

const sql = (value: unknown) => `'${String(value).replaceAll("'", "''")}'`
const MOBILE = { width: 390, height: 844 }

/** The link, through the phone's share sheet: what would have been sent. */
async function shareSheet(page: Page): Promise<() => Promise<string | null>> {
  await page.addInitScript(() => {
    Object.defineProperty(navigator, 'share', {
      configurable: true,
      value: async (data: ShareData) => { (window as unknown as { shared?: string }).shared = data.url },
    })
  })
  return () => page.evaluate(() => (window as unknown as { shared?: string }).shared ?? null)
}

const person = (page: Page, name: string) => page.getByRole('list', { name: 'Who’s in' }).getByRole('listitem').filter({ hasText: name })

// AL3 (#422): who the app has really told, and where the night waits for them. Mark has a phone and
// Sam has none: the night used to say the same of both.
test('AL3 a night says who has been told, Home holds it until they open it, and its link says what it is', async ({ signedIn, api, db, browser }, testInfo) => {
  const sam = await api('Sam')
  const samId = (await sam.get<{ id: string }>('/auth/me')).id
  const markId = (await (await api('Mark')).get<{ id: string }>('/auth/me')).id
  // A phone another case gave Sam would be told; this case is about having none.
  db.sql(`DELETE FROM push_subscriptions WHERE user_id = ${sql(samId)}`)
  const markPhone = await registerDevice(await api('Mark'), 'al3-mark')
  let nightId: string | null = null
  try {
    const craigApi = await api('Craig')
    const night = await craigApi.post<{ id: string; invitePath: string }>('/movie-night', { filters: {}, userIds: [markId, samId] })
    nightId = night.id
    const path = `/movie-night/${nightId}`

    // Craig: Mark was told, Sam was not, why, and the link to send instead.
    const craig = (await signedIn('Craig')).page
    await craig.setViewportSize(MOBILE)
    const shared = await shareSheet(craig)
    await craig.goto(path)
    await expect(person(craig, 'Mark')).toContainText('Told just now')
    await expect(person(craig, 'Sam')).toContainText('Not told yet')
    await expect.poll(() => pushesTo(markPhone).map((push) => push.title)).toEqual(['Craig asked you to a movie night'])
    await craig.screenshot({ path: testInfo.outputPath('al3-strip-390.png') })
    await person(craig, 'Sam').getByRole('button').click()
    const why = craig.getByRole('dialog', { name: 'Sam hasn’t been told' })
    await expect(why).toContainText('Sam has no phone set up for notifications, so the app can’t reach them.')
    await craig.screenshot({ path: testInfo.outputPath('al3-not-told-390.png') })
    await why.getByRole('button', { name: 'Share the link' }).click()
    await expect(why.getByRole('status')).toHaveText('Link shared.')
    expect(await shared()).toBe(new URL(night.invitePath, craig.url()).href)

    // Sam's phone, signed out: the link says what it is, and names nobody.
    const stranger = await browser.newContext({ serviceWorkers: 'block', viewport: MOBILE })
    const door = await stranger.newPage()
    await door.goto(night.invitePath)
    await expect(door.getByRole('heading', { level: 1 })).toHaveText('You’re invited to a movie night')
    await expect(door.getByText('you’ll land on it, ready to pick films.')).toBeVisible()
    await expect(door.locator('form')).toBeVisible()
    expect(await door.locator('main').innerText()).not.toMatch(/Craig|Mark|Sam/)
    await door.screenshot({ path: testInfo.outputPath('al3-signed-out-390.png') })
    await stranger.close()

    // Signed in, it is the first thing on Sam's Home, told or not.
    const samPage = (await signedIn('Sam')).page
    await samPage.setViewportSize(MOBILE)
    await samPage.goto('/')
    const needs = samPage.getByRole('region', { name: /Needs you/ })
    const invite = needs.getByRole('listitem').filter({ hasText: 'Craig asked you to a movie night' })
    await expect(invite).toContainText(/Tonight, with Mark\. \d+ films to pick from\./)
    await samPage.screenshot({ path: testInfo.outputPath('al3-home-invited-390.png') })
    await invite.getByRole('link', { name: 'Pick films' }).click()
    await expect(samPage).toHaveURL(new RegExp(`${path}$`))
    const films = samPage.getByRole('list', { name: 'Films to pick from' })
    await films.getByRole('button', { name: /^Pick / }).first().click()
    await expect(person(samPage, 'You')).toContainText('1 picked')

    // Opened, so it is no longer an invitation: the night in progress, until it ends.
    await samPage.getByRole('navigation', { name: 'Primary mobile navigation' }).getByRole('link', { name: 'Home' }).click()
    const going = samPage.getByRole('link', { name: /Movie night in progress/ })
    await expect(going).toContainText('Tonight with Craig and Mark')
    await expect(going).toContainText('you’ve picked 1')
    await expect(invite).toHaveCount(0)
    await samPage.screenshot({ path: testInfo.outputPath('al3-home-progress-390.png') })
    await craig.goto(path)
    await expect(person(craig, 'Sam')).toContainText('1 picked')

    // Over: gone from Home, and to somebody who was never on it the link says so.
    await craigApi.post(`${path}/end`)
    await samPage.reload()
    await expect(samPage.getByRole('heading', { level: 1 }).first()).toBeVisible()
    await expect(going).toHaveCount(0)
    db.sql(`DELETE FROM movie_night_participants WHERE session_id = ${sql(nightId)} AND user_id = ${sql(samId)}`)
    await samPage.goto(night.invitePath)
    await expect(samPage.getByText('That movie night is over')).toBeVisible()
    await expect(samPage.getByRole('link', { name: 'Start a movie night' })).toBeVisible()
    await samPage.screenshot({ path: testInfo.outputPath('al3-link-over-390.png') })
    expect(db.scalar(`SELECT count(*) FROM movie_night_participants WHERE session_id = ${sql(nightId)} AND user_id = ${sql(samId)}`)).toBe('0')
  } finally {
    if (nightId) db.sql(`DELETE FROM movie_night_sessions WHERE id = ${sql(nightId)}`)
  }
})

// A trip's "No reply yet" used to cover somebody the app had never told.
test('AL3 a cinema trip says who has not been told, with the link to send', async ({ signedIn, api, db }, testInfo) => {
  const samId = (await (await api('Sam')).get<{ id: string }>('/auth/me')).id
  const markId = (await (await api('Mark')).get<{ id: string }>('/auth/me')).id
  db.sql(`DELETE FROM push_subscriptions WHERE user_id = ${sql(samId)}`)
  await registerDevice(await api('Mark'), 'al3-mark-trip')
  const label = `al3-e2e:${randomUUID()}`
  const [film, showing] = [randomUUID(), randomUUID()]
  const venue = JSON.parse(db.scalar(`SELECT json_build_object('id',id,'source',source,'enabled',collection_enabled)::text FROM cinema_venues WHERE slug='cineworld-silverburn'`)) as { id: string; source: string; enabled: boolean }
  const starts = `${new Date(Date.now() + 5 * 86_400_000).toISOString().slice(0, 10)}T19:30:00`
  db.sql(`UPDATE cinema_venues SET collection_enabled=true WHERE id=${sql(venue.id)};
    INSERT INTO cinema_films (id,source,source_key,title,identity_status,evidence,original_year)
      VALUES (${sql(film)},${sql(venue.source)},${sql(label)},'AL3 Lantern Street','verified','{"tmdbId": 9300301, "year": 2026}'::jsonb,2026);
    INSERT INTO cinema_screenings (id,venue_id,film_id,source_key,identity_strength,local_date,source_local_start,starts_utc,formats,release_category,category_evidence,confirmation,last_seen_utc)
      VALUES (${sql(showing)},${sql(venue.id)},${sql(film)},${sql(`${label}:1`)},'opaque',${sql(starts.slice(0, 10))},${sql(starts)},${sql(starts)},'[]'::jsonb,'newRelease','{"run": "firstRun", "runReason": "first run"}'::jsonb,'confirmed',now() AT TIME ZONE 'utc')`)
  try {
    const trip = await (await api('Craig')).post<{ id: string }>('/cinema-trips', { clientRequestId: randomUUID(), filmKey: 'tmdb-9300301', showingId: showing, inviteeIds: [markId, samId] })
    const craig = (await signedIn('Craig')).page
    await craig.setViewportSize(MOBILE)
    const shared = await shareSheet(craig)
    await craig.goto(`/movie-night/trips/${trip.id}`)
    const going = craig.getByRole('region', { name: 'Who’s going' })
    await expect(going).toContainText('1 going · 1 no reply yet · Sam not told yet')
    await expect(going.getByRole('listitem').filter({ hasText: 'Mark' })).toContainText('Told just now, no reply yet')
    await expect(going.getByRole('listitem').filter({ hasText: 'Sam' })).toContainText('Not told yet')
    await expect(going.getByText('Sam has no phone set up for notifications, so send the link yourself.')).toBeVisible()
    await going.getByRole('button', { name: 'Share the link' }).scrollIntoViewIfNeeded()
    await craig.screenshot({ path: testInfo.outputPath('al3-trip-390.png') })
    await going.getByRole('button', { name: 'Share the link' }).click()
    await expect(going.getByRole('status')).toHaveText('Link shared.')
    expect(await shared()).toBe(craig.url())

    // The card on Movie night's At the cinema, where the trips are since AR1 (#449), says it too.
    await craig.goto('/movie-night/cinema')
    await expect(craig.getByRole('link', { name: /^AL3 Lantern Street/ })).toContainText('Sam not told yet')

    // Mark reads that Sam has not been told, and the link is Craig's to send.
    const mark = (await signedIn('Mark')).page
    await mark.setViewportSize(MOBILE)
    await mark.goto(`/movie-night/trips/${trip.id}`)
    await expect(mark.getByRole('region', { name: 'Who’s going' })).toContainText('Not told yet')
    await expect(mark.getByRole('button', { name: 'Share the link' })).toHaveCount(0)
  } finally {
    db.sql(`DELETE FROM cinema_trips WHERE film_key='tmdb-9300301';
      DELETE FROM cinema_films WHERE source_key=${sql(label)};
      UPDATE cinema_venues SET collection_enabled=${String(venue.enabled)} WHERE id=${sql(venue.id)}`)
  }
})
