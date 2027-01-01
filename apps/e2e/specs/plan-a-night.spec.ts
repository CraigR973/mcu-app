import { phoneShots } from '../support/phone.ts'
import { hold, placesDrawn, watchPlaces } from '../support/places.ts'
import { expect, test } from '../support/test.ts'

// #481: "Plan a night" was drawn at once and the nights then arrived above it, so a tap in that
// instant missed it or opened a night (seen in Firefox on `main`, 31 Dec). Every place each button is
// drawn at, frame by frame, is kept: there is to be only one, whichever read answers last.
const CLEAR = "DELETE FROM notifications WHERE dedupe_key LIKE 'watchlist-added:%'; DELETE FROM watchlists; UPDATE movie_night_sessions SET status = 'ended', ended_at_utc = timezone('utc', now()) WHERE status = 'open'"
const BUTTONS = ['Plan a night', 'New watchlist']
const NIGHTS = '/api/v1/movie-night'
const WATCHLISTS = '/api/v1/watchlists'

test.beforeEach(({ db }) => { db.sql(CLEAR) })
test.afterEach(({ db }) => { db.sql(CLEAR) })

for (const last of [NIGHTS, WATCHLISTS]) {
  test(`the movie night buttons are drawn where they stay when ${last} answers last`, async ({ signedIn, api }) => {
    const craig = await api('Craig')
    const markId = (await (await api('Mark')).get<{ id: string }>('/auth/me')).id
    await craig.post('/movie-night', { userIds: [] })
    await craig.post('/watchlists', { name: 'Sunday matinees', userIds: [markId] })

    const { page } = await signedIn('Craig')
    await page.setViewportSize({ width: 390, height: 844 })
    await watchPlaces(page, BUTTONS)
    const release = await hold(page, last)
    const other = page.waitForResponse((response) => new URL(response.url()).pathname === (last === NIGHTS ? WATCHLISTS : NIGHTS))
    await page.goto('/movie-night')
    await other
    const waiting = page.getByText(last === NIGHTS ? 'Getting your movie nights' : 'Getting your watchlists')
    await expect(waiting).toBeVisible()
    // The nights alone are enough to plan one.
    await expect(page.getByRole('button', { name: 'Plan a night' })).toHaveCount(last === NIGHTS ? 0 : 1)
    release()
    await expect(page.getByRole('list', { name: 'Coming up' })).toBeVisible()
    await expect(page.getByRole('link', { name: /Sunday matinees/ })).toBeVisible()
    await expect(waiting).toHaveCount(0)
    const places = await placesDrawn(page)
    for (const name of BUTTONS) expect(places[name], `${name} was drawn at ${JSON.stringify(places[name])}`).toHaveLength(1)
  })
}

test('the movie night tab as it loads, and loaded, on a phone', async ({ signedIn, api }, testInfo) => {
  await (await api('Craig')).post('/movie-night', { userIds: [] })
  for (const [screen, path, text] of [['nights', NIGHTS, 'Getting your movie nights'], ['watchlists', WATCHLISTS, 'Getting your watchlists']] as const) {
    await phoneShots(signedIn, 'Craig', `plan-a-night-${screen}`, '/movie-night', {
      prepare: async (page) => { await hold(page, path) },
      ready: async (page) => { await expect(page.getByText(text)).toBeVisible() },
    }, testInfo)
  }
  await phoneShots(signedIn, 'Craig', 'plan-a-night-loaded', '/movie-night', {
    ready: async (page) => { await expect(page.getByRole('button', { name: 'New watchlist' })).toBeVisible() },
  }, testInfo)
})
