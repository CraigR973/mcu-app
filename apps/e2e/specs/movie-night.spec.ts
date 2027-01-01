import type { Page, Route } from '@playwright/test'
import { posters } from '../support/cinema-view.ts'
import { pushesTo, registerDevice } from '../support/push.ts'
import { filmId } from '../support/films.ts'
import { expect, test } from '../support/test.ts'

/** A night for tonight from the tab. A night goes only to whoever is ticked, and nobody is to begin
 *  with (AJ2, #411), so there is nothing to start until somebody is (AL5, #422). */
async function startForMark(page: Page) {
  await page.goto('/movie-night')
  await page.getByRole('button', { name: 'Plan a night' }).click()
  await expect(page.getByRole('button', { name: 'Choose who’s in' })).toBeDisabled()
  await page.getByRole('checkbox', { name: 'Mark' }).check()
  await page.getByRole('button', { name: 'Start and ask Mark' }).click()
  await expect(page).toHaveURL(/\/movie-night\/[0-9a-f-]{36}$/)
}

/** Put a film on the night's list, shelf or not, from the list's own search. */
async function addByName(page: Page, title: string) {
  const button = page.getByRole('button', { name: 'Add a film' })
  const search = page.getByRole('combobox', { name: 'Search for a film to add' })
  await expect(button.or(search)).toBeVisible()
  if (await button.isVisible()) await button.click()
  await search.fill(title)
  await page.getByRole('option', { name: new RegExp(title) }).first().click()
  await expect(page.getByRole('list', { name: 'The list' }).getByRole('listitem', { name: title })).toBeVisible()
}

/** No night is coming as a case starts, and none is left behind it. */
const NONE_COMING = "UPDATE movie_night_sessions SET status = 'ended', ended_at_utc = timezone('utc', now()) WHERE status = 'open'"
test.beforeEach(({ db }) => {
  db.sql(NONE_COMING)
})
test.afterEach(({ db }) => {
  db.sql(NONE_COMING)
})

test.describe('movie night', () => {
  test('Craig plans a night, the push opens it for Mark, and Mark chooses a film from its list', async ({ signedIn, api }) => {
    const craigPhone = await registerDevice(await api('Craig'), 'craig-phone')
    const markPhone = await registerDevice(await api('Mark'), 'mark-phone')
    // Next December, so the night is still to come, and December is GMT whatever the year.
    const year = new Date().getUTCFullYear() + 1

    const craig = await signedIn('Craig')
    await craig.page.goto('/movie-night')
    await craig.page.getByRole('button', { name: 'Plan a night' }).click()
    await craig.page.getByRole('button', { name: 'Pick a date' }).click()
    await craig.page.getByLabel('Date and time').fill(`${String(year)}-12-01T20:30`)
    await craig.page.getByRole('checkbox', { name: 'Mark' }).check()
    await craig.page.getByRole('button', { name: 'Start and ask Mark' }).click()
    await expect(craig.page).toHaveURL(/\/movie-night\/[0-9a-f-]{36}$/)
    const nightUrl = new URL(craig.page.url()).pathname
    const whoIn = craig.page.getByRole('list', { name: 'Who’s in' })
    await expect(whoIn.getByRole('listitem').filter({ hasText: 'Mark' })).toContainText('Told just now')
    await expect(craig.page.getByRole('heading', { level: 1 })).toContainText(`1 Dec ${String(year)} with Mark`)

    await expect.poll(() => pushesTo(markPhone).length, { message: 'a push to Mark' }).toBeGreaterThan(0)
    const [invite] = pushesTo(markPhone)
    expect(invite.title).toBe('Craig asked you to a movie night')
    expect(invite.url).toBe(nightUrl)
    expect(invite.body).toContain(`Planned for 1 Dec ${String(year)} at 20:30 GMT`)
    await addByName(craig.page, 'Tidewater Almanac')

    // Mark upvotes what Craig added, and puts it on.
    const mark = await signedIn('Mark')
    await mark.page.goto(invite.url as string)
    await expect(mark.page.getByRole('heading', { level: 1 })).toHaveText(new RegExp(`^Craig wants a film for \\w{3} 1 Dec ${String(year)}$`))
    const card = mark.page.getByRole('list', { name: 'The list' }).getByRole('listitem', { name: 'Tidewater Almanac' })
    await expect(card).toContainText('Upvoted by Craig')
    await card.getByRole('button', { name: /^Upvote Tidewater Almanac/ }).click()
    await expect(card).toContainText('Upvoted by you and Craig')
    await card.getByRole('button', { name: /Tidewater Almanac$/ }).filter({ hasText: 'Watch this' }).click()
    await expect(mark.page.getByRole('heading', { level: 1 })).toHaveText(/^Film for /)

    // Craig is told by push, and a fresh page shows the film.
    await expect.poll(() => pushesTo(craigPhone).map((p) => p.title).join('|')).toContain('Tidewater Almanac')
    await craig.page.reload()
    await expect(craig.page.getByRole('heading', { level: 2, name: 'Tidewater Almanac' })).toBeVisible()
  })

  test('a page left open on the night is told of the chosen film as it happens', async ({ signedIn, api, browserName }) => {
    // Under Playwright's WebKit an open page did not show what Chromium and Firefox show within a
    // second (OWNER-ACTIONS 16b; DECISIONS.md #285).
    test.skip(browserName === 'webkit', "Playwright's WebKit does not show a live change on an open page; unproven for Safari")
    await registerDevice(await api('Craig'), 'craig-phone')
    await registerDevice(await api('Mark'), 'mark-phone')

    const craig = await signedIn('Craig')
    await startForMark(craig.page)
    const nightUrl = new URL(craig.page.url()).pathname
    await addByName(craig.page, 'Tidewater Almanac')

    const mark = await signedIn('Mark')
    await mark.page.goto(nightUrl)
    await mark.page.getByRole('button', { name: /^Watch this tonight: Tidewater Almanac/ }).click()

    // Craig has not touched his page: the choice arrives over the live stream.
    await expect(craig.page.getByRole('heading', { level: 1 })).toHaveText('Tonight’s film')
  })
})

test('a film page adds its film to the night coming, names it and stays, and the next upvotes it', async ({ signedIn, api }, testInfo) => {
  const title = 'Filler Feature 031'
  const craig = await api('Craig')
  const id = await filmId(craig, title)
  const markId = (await (await api('Mark')).get<{ id: string }>('/auth/me')).id
  const night = await craig.post<{ id: string }>('/movie-night', { userIds: [markId] })
  for (const [who, said] of [['Craig', /^Added to the movie night: /], ['Mark', /^It was already on the movie night: .* It has your upvote\.$/]] as const) {
    const { page } = await signedIn(who)
    await page.setViewportSize({ width: 375, height: 812 })
    await page.goto(`/movies/${id}`)
    await page.getByRole('button', { name: 'Add to movie night' }).click()
    await expect(page.getByText(said)).toBeVisible()
    await expect(page).toHaveURL(new RegExp(`/movies/${id}$`))
    await page.screenshot({ path: testInfo.outputPath(`au2-film-page-${who}-375.png`) })
    if (who === 'Mark') {
      await page.getByRole('link', { name: 'See that night' }).click()
      await expect(page).toHaveURL(new RegExp(`/movie-night/${night.id}$`))
      await expect(page.getByRole('list', { name: 'The list' }).getByRole('listitem', { name: title })).toContainText('Upvoted by you and Craig')
    }
  }
})

test('a poster failure cannot move "Add to movie night" during a click', async ({ signedIn, api }) => {
  const craig = await signedIn('Craig')
  await craig.page.setViewportSize({ width: 375, height: 812 })
  const title = 'Filler Feature 031'
  const id = await filmId(await api('Craig'), title)
  let failPoster!: () => void
  let loadFallback!: () => void
  let requestedPoster!: () => void
  const posterRequested = new Promise<void>((resolve) => { requestedPoster = resolve })
  const posterFailure = new Promise<void>((resolve) => { failPoster = resolve })
  const fallbackReady = new Promise<void>((resolve) => { loadFallback = resolve })
  // Only the film page's poster and fallback are held: the harness waits for every other one
  // before it navigates (#367).
  const onFilmPage = (route: Route) => new URL(route.request().frame().url()).pathname === `/movies/${id}`
  await craig.page.route('https://image.tmdb.org/t/p/w342/**', async (route) => {
    if (!onFilmPage(route)) return route.continue()
    requestedPoster()
    await posterFailure
    await route.fulfill({ status: 404, contentType: 'text/html', body: 'Poster unavailable' })
  })
  await craig.page.route('**/placeholder-poster.svg', async (route) => {
    if (!onFilmPage(route)) return route.continue()
    await fallbackReady
    await route.fulfill({ contentType: 'image/svg+xml', body: '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 200 300"></svg>' })
  })
  try {
    await craig.page.goto(`/movies/${id}`)
    await posterRequested
    const poster = craig.page.getByRole('img', { name: `${title} poster` })
    const add = craig.page.getByRole('button', { name: 'Add to movie night' })
    await expect(add).toBeVisible()
    const before = await poster.boundingBox()
    const actionBefore = await add.boundingBox()
    expect(before).not.toBeNull()
    expect(actionBefore).not.toBeNull()
    await craig.page.mouse.move(actionBefore!.x + actionBefore!.width / 2, actionBefore!.y + actionBefore!.height / 2)
    // Layout position excludes the button's intentional animated 1px press transform.
    const actionLayoutBefore = await add.evaluate((element) => {
      if (!(element instanceof HTMLButtonElement)) throw new Error('The movie night action is not a button')
      return element.offsetTop
    })
    await craig.page.mouse.down()
    failPoster()
    await expect(poster).toHaveAttribute('src', '/placeholder-poster.svg')
    // Observe the failed-image interval, before the local fallback finishes loading.
    await craig.page.evaluate(() => new Promise<void>((resolve) => requestAnimationFrame(() => requestAnimationFrame(() => resolve()))))
    const failed = await poster.boundingBox()
    const actionLayoutFailed = await add.evaluate((element) => {
      if (!(element instanceof HTMLButtonElement)) throw new Error('The movie night action is not a button')
      return element.offsetTop
    })
    expect(failed?.height).toBeCloseTo(before!.height, 0)
    expect(actionLayoutFailed).toBe(actionLayoutBefore)
    await craig.page.mouse.up()
    // The tap landed: the film's page says so, and stays.
    await expect(craig.page.getByRole('link', { name: 'Plan a night' })).toHaveAttribute('href', '/movie-night')
    await expect(craig.page).toHaveURL(new RegExp(`/movies/${id}$`))
  } finally {
    failPoster()
    loadFallback()
  }
})

test('Home deals unwatched films without repeats and choosing does not log a watch', async ({ signedIn, api, db }, testInfo) => {
  const user = await signedIn('Craig')
  await user.page.setViewportSize({ width: 375, height: 812 })
  await user.page.goto('/dashboard')
  // AC2 (#337): Feeling lucky is inside Home's featured film, and opening the film is the choice.
  const lucky = user.page.getByRole('group', { name: 'Feeling lucky' })
  const featured = user.page.locator('section').filter({ has: lucky })
  await lucky.getByRole('checkbox').check()
  const before = db.scalar('SELECT count(*) FROM watch_log')
  const suggestionsBefore = db.scalar('SELECT count(*) FROM movie_night_suggestions')
  const dealt: string[] = []
  for (let i = 0; i < 3; i += 1) {
    const response = user.page.waitForResponse((r) => r.url().endsWith('/api/v1/feeling-lucky') && r.request().method() === 'POST')
    await lucky.getByRole('button', { name: /^Deal (a film|another)$/ }).click()
    const answer = await response
    expect(answer.status()).toBe(200)
    const body = await answer.json() as { film: { id: string; title: string; watched: boolean } }
    expect(body.film.watched).toBe(false)
    expect(dealt).not.toContain(body.film.id)
    dealt.push(body.film.id)
    await expect(featured.getByRole('heading', { name: body.film.title })).toBeVisible()
  }
  await featured.scrollIntoViewIfNeeded()
  await user.page.screenshot({ path: testInfo.outputPath('aa6-home-375.png') })
  await expect(featured.getByRole('link', { name: 'Open the film' })).toHaveAttribute('href', `/movies/${dealt[2]}`)
  expect(db.scalar('SELECT count(*) FROM watch_log')).toBe(before)
  expect(db.scalar('SELECT count(*) FROM movie_night_suggestions')).toBe(suggestionsBefore)
  // Dealing on Home has not created a movie-night suggestion.
  const caller = await api('Craig')
  const allSeen = await caller.post<{ film: unknown }>('/feeling-lucky', { excludedIds: dealt, unwatchedOnly: true })
  expect(allSeen.film).toBeTruthy() // The remaining Archive is still available.
})

test('a poster failure on Home cannot move the deal during a click', async ({ signedIn, db }) => {
  const { page } = await signedIn('Craig')
  await page.setViewportSize({ width: 375, height: 812 })
  // Every other poster is drawn, so nothing has fetched the placeholder before the dealt film needs it.
  await posters(page)
  // The deal is random, and a film with no poster asks for none: the case then waited for good (1 Jan, on `main`).
  const posterless = JSON.parse(db.scalar("SELECT coalesce(json_agg(id), '[]')::text FROM movies WHERE poster_path IS NULL")) as string[]
  await page.route('**/api/v1/feeling-lucky', async (route) => {
    const asked = route.request().postDataJSON() as { excludedIds: string[] } | null
    if (!asked) return route.continue()
    await route.continue({ postData: JSON.stringify({ ...asked, excludedIds: [...asked.excludedIds, ...posterless] }) })
  })
  let dealing = false
  let failPoster!: () => void
  let loadFallback!: () => void
  let requestedPoster!: () => void
  let requestedFallback!: () => void
  const posterRequested = new Promise<void>((resolve) => { requestedPoster = resolve })
  const posterFailure = new Promise<void>((resolve) => { failPoster = resolve })
  const fallbackRequested = new Promise<void>((resolve) => { requestedFallback = resolve })
  const fallbackReady = new Promise<void>((resolve) => { loadFallback = resolve })
  // Only the featured film asks for this size on Home; its first poster, before the deal, is drawn.
  await page.route('https://image.tmdb.org/t/p/w342/**', async (route) => {
    if (!dealing) return route.fallback()
    requestedPoster()
    await posterFailure
    await route.fulfill({ status: 404, contentType: 'text/html', body: 'Poster unavailable' })
  })
  await page.route('**/placeholder-poster.svg', async (route) => {
    if (!dealing) return route.fallback()
    requestedFallback()
    await fallbackReady
    await route.fallback()
  })
  try {
    await page.goto('/dashboard')
    const lucky = page.getByRole('group', { name: 'Feeling lucky' })
    const poster = page.locator('section').filter({ has: lucky }).locator('img')
    dealing = true
    await lucky.getByRole('button', { name: /^Deal (a film|another)$/ }).click()
    await expect(lucky.getByRole('button', { name: 'Start again' })).toBeVisible()
    await posterRequested
    const another = lucky.getByRole('button', { name: 'Deal another' })
    await expect(another).toBeEnabled()
    await another.scrollIntoViewIfNeeded()
    // Layout position excludes the button's intentional animated 1px press transform.
    const layoutTop = () => another.evaluate((element) => {
      if (!(element instanceof HTMLButtonElement)) throw new Error('Deal another is not a button')
      return element.offsetTop
    })
    const before = await poster.boundingBox()
    const target = await another.boundingBox()
    expect(before).not.toBeNull()
    expect(target).not.toBeNull()
    const topBefore = await layoutTop()
    await page.mouse.move(target!.x + target!.width / 2, target!.y + target!.height / 2)
    await page.mouse.down()
    failPoster()
    // The poster has failed and its placeholder has not come: the moment the box once gave way.
    await expect(poster).toHaveAttribute('src', '/placeholder-poster.svg')
    await fallbackRequested
    await page.evaluate(() => new Promise<void>((resolve) => requestAnimationFrame(() => requestAnimationFrame(() => resolve()))))
    const failed = await poster.boundingBox()
    expect(failed?.height).toBeCloseTo(before!.height, 0)
    expect(await layoutTop()).toBe(topBefore)
    const dealtAgain = page.waitForResponse((r) => r.url().endsWith('/api/v1/feeling-lucky') && r.request().method() === 'POST')
    await page.mouse.up()
    expect((await dealtAgain).status()).toBe(200)
  } finally {
    failPoster()
    loadFallback()
  }
})

