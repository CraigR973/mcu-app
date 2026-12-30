import type { Page, Route } from '@playwright/test'
import { posters } from '../support/cinema-view.ts'
import { runJob } from '../support/cli.ts'
import { pushesTo, registerDevice } from '../support/push.ts'
import { filmId } from '../support/films.ts'
import { expect, test } from '../support/test.ts'

/** A night for tonight from the tab. A night goes only to whoever is ticked, and nobody is to begin
 *  with (AJ2, #411), so there is nothing to start until somebody is (AL5, #422). */
async function startForMark(page: Page) {
  await page.goto('/movie-night')
  await expect(page.getByRole('button', { name: 'Choose who’s in' })).toBeDisabled()
  await page.getByRole('checkbox', { name: 'Mark' }).check()
  await page.getByRole('button', { name: 'Start and ask Mark' }).click()
  await expect(page).toHaveURL(/\/movie-night\/[0-9a-f-]{36}$/)
}

test.describe('movie night', () => {
  test('Craig starts a night for Mark, the push opens it for him, they pick the same film and both see the match', async ({ signedIn, api }) => {
    const craigPhone = await registerDevice(await api('Craig'), 'craig-phone')
    const markPhone = await registerDevice(await api('Mark'), 'mark-phone')
    // Next December, so the night is still to come: since AE10 a planned night nobody touched
    // closes two days after its planned start (#355), and December is GMT whatever the year.
    const year = new Date().getUTCFullYear() + 1

    const craig = await signedIn('Craig')
    await craig.page.goto('/movie-night')
    await craig.page.getByRole('button', { name: 'Pick a date' }).click()
    await craig.page.getByLabel('Date and time').fill(`${String(year)}-12-01T20:30`)
    // AE10 (#355), proposal A: who is watching is ticked as it starts, and the push goes at once.
    await craig.page.getByRole('checkbox', { name: 'Mark' }).check()
    await craig.page.getByRole('button', { name: 'Start and ask Mark' }).click()
    await expect(craig.page).toHaveURL(/\/movie-night\/[0-9a-f-]{36}$/)
    const nightUrl = new URL(craig.page.url()).pathname
    // AL2 (#422): the night opens on its films, with who is in above them. Mark is in it already,
    // and his phone has taken it (AL3).
    const whoIn = craig.page.getByRole('list', { name: 'Who’s in' })
    await expect(whoIn.getByRole('listitem').filter({ hasText: 'Mark' })).toContainText('Told just now')
    await expect(craig.page.getByRole('heading', { level: 1 })).toContainText(`1 Dec ${String(year)} with Mark`)

    // What reached Mark's phone says which night to open.
    await expect.poll(() => pushesTo(markPhone).length, { message: 'a push to Mark' }).toBeGreaterThan(0)
    const [invite] = pushesTo(markPhone)
    expect(invite.title).toBe('Craig asked you to a movie night')
    expect(invite.url).toBe(nightUrl)
    expect(invite.body).toContain(`Planned for 1 Dec ${String(year)} at 20:30 GMT`)

    // Both look at the same list; Craig picks the first film on it.
    const firstPick = craig.page.getByRole('list', { name: 'Films to pick from' }).getByRole('button', { name: /^Pick / }).first()
    const film = (await firstPick.innerText()).replace(/\s+/g, ' ').replace(/^Pick\s*/, '').trim()
    await firstPick.click()
    await expect(whoIn.getByRole('listitem').first()).toContainText('1 picked')

    // Mark opens the night the way the notification does: by its address. It says who is asking,
    // and for when (AL4, #422).
    const mark = await signedIn('Mark')
    await mark.page.goto(invite.url as string)
    await expect(mark.page.getByRole('heading', { level: 1 })).toHaveText(new RegExp(`^Craig wants a film for \\w{3} 1 Dec ${String(year)}$`))
    await mark.page.getByRole('button', { name: `Pick ${film}` }).click()
    await expect(mark.page.getByText("It's a match")).toBeVisible()

    // Craig is told by push.
    await expect.poll(() => pushesTo(craigPhone).map((p) => p.title).join('|')).toContain('match')

    // The match is stored on the night: a fresh page, with no live message, still shows it, for
    // either person, and the night names the film.
    await mark.page.reload()
    await expect(mark.page.getByText("It's a match")).toBeVisible()
    await expect(mark.page.getByText(film).first()).toBeVisible()
    await craig.page.reload()
    await expect(craig.page.getByText("It's a match")).toBeVisible()
    await expect(craig.page.getByText(film).first()).toBeVisible()
  })

  test("a page left open on the night is told of the match as it happens", async ({ signedIn, api, browserName }) => {
    // Visible in the report, with its reason. Under Playwright's WebKit the open page did not show
    // the match that Chromium and Firefox show within a second, while a second listener on the
    // same stream received the night's events. Whether Safari does the same is for a real iPhone
    // (OWNER-ACTIONS 16b); the push and the stored match, held on all three browsers by the case
    // above, are how a person is told there. DECISIONS.md #285.
    test.skip(browserName === 'webkit', "Playwright's WebKit does not show a live match on an open page; unproven for Safari")
    await registerDevice(await api('Craig'), 'craig-phone')
    await registerDevice(await api('Mark'), 'mark-phone')

    const craig = await signedIn('Craig')
    await startForMark(craig.page)
    const nightUrl = new URL(craig.page.url()).pathname
    const whoIn = craig.page.getByRole('list', { name: 'Who’s in' })
    await expect(whoIn.getByRole('listitem').filter({ hasText: 'Mark' })).toBeVisible()
    const firstPick = craig.page.getByRole('list', { name: 'Films to pick from' }).getByRole('button', { name: /^Pick / }).first()
    const film = (await firstPick.innerText()).replace(/\s+/g, ' ').replace(/^Pick\s*/, '').trim()
    await firstPick.click()
    await expect(whoIn.getByRole('listitem').first()).toContainText('1 picked')

    const mark = await signedIn('Mark')
    await mark.page.goto(nightUrl)
    await mark.page.getByRole('button', { name: `Pick ${film}` }).click()
    await expect(mark.page.getByText("It's a match")).toBeVisible()

    // Craig has not touched his page: the match arrives over the live stream.
    await expect(craig.page.getByText("It's a match")).toBeVisible()
  })
})


test('a film page puts a dealt film forward without losing its pick', async ({ signedIn }, testInfo) => {
  const craig = await signedIn('Craig')
  await startForMark(craig.page)
  const tonight = craig.page.url()
  await craig.page.setViewportSize({ width: 375, height: 812 })
  const list = craig.page.getByRole('list', { name: 'Films to pick from' })
  // The last film dealt, so going to the top of the list is a move that can be seen.
  const row = list.getByRole('button', { name: /^Pick / }).last().locator('xpath=ancestor::li')
  const pick = row.getByRole('button', { name: /^Pick / })
  const title = (await pick.innerText()).replace(/^Pick\s*/, '').trim()
  await pick.click()
  const picked = list.getByRole('listitem').filter({ has: craig.page.getByRole('button', { name: `Picked ${title}`, exact: true }) })
  await picked.getByRole('button', { expanded: false }).click()
  await picked.getByRole('link', { name: 'Open its page' }).click()
  await craig.page.getByRole('button', { name: 'Add to movie night' }).click()
  // The film's page stays (AT1), and its link is to the night just started, not an older open one
  // from a list read before it (13 Nov).
  await craig.page.getByRole('link', { name: 'View the night' }).click()
  await expect(craig.page).toHaveURL(tonight)
  // AL2 (#422): people's ideas come first, in the one list, and the film is on it once.
  const top = list.getByRole('listitem').first()
  await expect(top.getByRole('button', { name: `Picked ${title}`, exact: true })).toBeVisible()
  await expect(top).toContainText('Your idea')
  await expect(list.getByRole('button', { name: new RegExp(`^Pick(ed)? ${title.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')}$`) })).toHaveCount(1)
  await craig.page.screenshot({ path: testInfo.outputPath('aa4-night-375.png'), fullPage: false })
})

test('a poster failure cannot move the movie-night action during a click', async ({ signedIn, api }) => {
  const craig = await signedIn('Craig')
  await craig.page.setViewportSize({ width: 375, height: 812 })
  await startForMark(craig.page)
  const nightUrl = new URL(craig.page.url()).pathname
  const title = 'Filler Feature 031'
  const id = await filmId(await api('Craig'), title)
  let failPoster!: () => void
  let loadFallback!: () => void
  let requestedPoster!: () => void
  const posterRequested = new Promise<void>((resolve) => { requestedPoster = resolve })
  const posterFailure = new Promise<void>((resolve) => { failPoster = resolve })
  const fallbackReady = new Promise<void>((resolve) => { loadFallback = resolve })
  // Only the film page's poster and fallback are held. The night page's own fallbacks, still
  // loading when the case leaves it, go through: the harness waits for them before it navigates
  // (#367), and a hold on them would never let it.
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
      if (!(element instanceof HTMLButtonElement)) throw new Error('Movie-night action is not a button')
      return element.offsetTop
    })
    await craig.page.mouse.down()
    failPoster()
    await expect(poster).toHaveAttribute('src', '/placeholder-poster.svg')
    // Observe the failed-image interval, before the local fallback finishes loading.
    await craig.page.evaluate(() => new Promise<void>((resolve) => requestAnimationFrame(() => requestAnimationFrame(() => resolve()))))
    const failed = await poster.boundingBox()
    const actionLayoutFailed = await add.evaluate((element) => {
      if (!(element instanceof HTMLButtonElement)) throw new Error('Movie-night action is not a button')
      return element.offsetTop
    })
    expect(failed?.height).toBeCloseTo(before!.height, 0)
    expect(actionLayoutFailed).toBe(actionLayoutBefore)
    await craig.page.mouse.up()
    // The tap landed: the film's page says which night took it, and stays.
    await expect(craig.page.getByRole('link', { name: 'View the night' })).toHaveAttribute('href', nightUrl)
    await expect(craig.page).toHaveURL(new RegExp(`/movies/${id}$`))
  } finally {
    failPoster()
    loadFallback()
  }
})


test('AA5: night details use personal history, shelf locations and the nightly IMDb file', async ({ api, db, signedIn }, testInfo) => {
  test.setTimeout(120_000) // Includes the real nightly command, with every provider faked.
  const craigApi = await api('Craig')
  await craigApi.post('/collection', { tmdbId: 1501, formats: ['blu_ray'], section: 'Front', shelf: '2nd', hasPlaybackIssues: false })
  const movieId = db.scalar('SELECT id FROM movies WHERE tmdb_id = 1501')
  await craigApi.post('/watch-log', { movieId, watchedAt: '2026-10-20', personalRating: 4.5 })
  const night = await craigApi.post<{ id: string }>('/movie-night', {})
  // AJ2 (#411): a night goes only to the people named; this one is for Mark.
  const markId = (await (await api('Mark')).get<{ id: string }>('/auth/me')).id
  await craigApi.post(`/movie-night/${night.id}/send`, { userIds: [markId] })
  const picked = await craigApi.post<{ items: { suggestionId: string; movieId: string | null; tmdbId: number | null }[] }>(`/movie-night/${night.id}/suggestions`, { movieId })
  const shelf = picked.items.find((item) => item.movieId === movieId)
  expect(shelf).toBeTruthy()
  const extended = await craigApi.post<typeof picked>(`/movie-night/${night.id}/suggestions`, { tmdbId: 1201, title: 'Rooftop Opera', year: 2014 })
  const outside = extended.items.find((item) => item.tmdbId === 1201)
  expect(outside).toBeTruthy()
  const run = runJob('src.scripts.spec_backfill')
  expect(run.status, run.output).toBe(0)
  expect(run.output).toContain('IMDb ratings:')
  const craig = await signedIn('Craig')
  await craig.page.setViewportSize({ width: 375, height: 812 })
  await craig.page.goto(`/movie-night/${night.id}`)
  await craig.page.getByRole('button', { name: /Velvet Observatory 2018/, expanded: false }).click()
  const details = craig.page.locator(`#film-details-${shelf!.suggestionId}`)
  await expect(details.getByRole('list', { name: 'Watch history and personal ratings' })).toContainText('Craig: last watched 20 Oct 2026 · 4.5/5')
  await expect(details.getByRole('list', { name: 'Watch history and personal ratings' })).toContainText('Mark: no watch logged · not rated')
  await expect(details.getByText('Our copies')).toBeVisible()
  await expect(details).toContainText('8.2/10 · 1234 votes')
  await expect(details.getByRole('link', { name: 'Letterboxd' })).toHaveAttribute('href', 'https://letterboxd.com/imdb/tt0001501/')
  await details.getByRole('link', { name: 'Letterboxd' }).scrollIntoViewIfNeeded()
  await craig.page.screenshot({ path: testInfo.outputPath('aa5-details-375.png') })
  await craig.page.getByRole('button', { name: /Rooftop Opera 2014/, expanded: false }).click()
  const external = craig.page.locator(`#film-details-${outside!.suggestionId}`)
  await expect(external).toContainText('1h 52m')
  await expect(external).toContainText('Fake Stream')
  await expect(external).toContainText('8.2/10 · 1234 votes')
  await expect(external.getByRole('link', { name: 'JustWatch via TMDB' })).toHaveAttribute('href', /themoviedb\.org/)
  expect(db.scalar('SELECT count(*) FROM movies WHERE tmdb_id = 1201')).toBe('0')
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

test('a poster failure on Home cannot move the deal during a click', async ({ signedIn }) => {
  const { page } = await signedIn('Craig')
  await page.setViewportSize({ width: 375, height: 812 })
  // Every other poster is drawn, so nothing has fetched the placeholder before the dealt film needs it.
  await posters(page)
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

test('a poster failure on the match card cannot move "Watch this tonight" during a click', async ({ signedIn, api }) => {
  // Two people agree on a film before the card is opened, so its poster is the one that loads with it.
  const craigApi = await api('Craig')
  const markApi = await api('Mark')
  const markId = (await markApi.get<{ id: string }>('/auth/me')).id
  const night = (await craigApi.post<{ id: string }>('/movie-night', { filters: {}, userIds: [markId] })).id
  const { items } = await craigApi.get<{ items: { suggestionId: string; posterPath: string | null }[] }>(`/movie-night/${night}/candidates`)
  const film = items.find((item) => item.posterPath)
  expect(film).toBeTruthy()
  for (const caller of [craigApi, markApi]) await caller.post(`/movie-night/${night}/votes`, { suggestionId: film!.suggestionId, liked: true })

  const { page } = await signedIn('Craig')
  await page.setViewportSize({ width: 375, height: 812 })
  // Every other poster is drawn, so nothing has fetched the placeholder before the card's needs it.
  await posters(page)
  let failPoster!: () => void
  let loadFallback!: () => void
  let requestedPoster!: () => void
  let requestedFallback!: () => void
  const posterRequested = new Promise<void>((resolve) => { requestedPoster = resolve })
  const posterFailure = new Promise<void>((resolve) => { failPoster = resolve })
  const fallbackRequested = new Promise<void>((resolve) => { requestedFallback = resolve })
  const fallbackReady = new Promise<void>((resolve) => { loadFallback = resolve })
  // Only the card's own poster asks for this size on the night's page.
  await page.route('https://image.tmdb.org/t/p/w342/**', async (route) => {
    requestedPoster()
    await posterFailure
    await route.fulfill({ status: 404, contentType: 'text/html', body: 'Poster unavailable' })
  })
  await page.route('**/placeholder-poster.svg', async (route) => {
    requestedFallback()
    await fallbackReady
    await route.fallback()
  })
  try {
    await page.goto(`/movie-night/${night}`)
    const card = page.getByRole('status').filter({ hasText: "It's a match" })
    const watch = card.getByRole('button', { name: 'Watch this tonight' })
    await expect(watch).toBeEnabled()
    await posterRequested
    await watch.scrollIntoViewIfNeeded()
    // Layout position excludes the button's intentional animated 1px press transform.
    const layoutTop = () => watch.evaluate((element) => {
      if (!(element instanceof HTMLButtonElement)) throw new Error('Watch this tonight is not a button')
      return element.offsetTop
    })
    const poster = card.locator('img')
    const before = await poster.boundingBox()
    const target = await watch.boundingBox()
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
    await page.mouse.up()
    await expect(page.getByRole('heading', { level: 1 })).toHaveText('Tonight’s film')
  } finally {
    failPoster()
    loadFallback()
  }
})

test('a night deals within its filters and choosing promotes its seed without losing a vote', async ({ signedIn, api, db }, testInfo) => {
  const caller = await api('Craig')
  await caller.post('/collection', { tmdbId: 1601, formats: ['blu_ray'], section: 'Front', shelf: '2nd', hasPlaybackIssues: false })
  const movieId = db.scalar('SELECT id FROM movies WHERE tmdb_id = 1601')
  const night = await caller.post<{ id: string }>('/movie-night', { filters: { decadeFrom: 1930, decadeTo: 1939 } })
  // AJ2 (#411): a night goes only to the people named; this one is for Mark.
  const markId = (await (await api('Mark')).get<{ id: string }>('/auth/me')).id
  await caller.post(`/movie-night/${night.id}/send`, { userIds: [markId] })
  const list = await caller.get<{ items: { movieId: string | null; suggestionId: string }[] }>(`/movie-night/${night.id}/candidates`)
  const seed = list.items.find((film) => film.movieId === movieId)
  expect(seed).toBeTruthy()
  await caller.post(`/movie-night/${night.id}/votes`, { suggestionId: seed!.suggestionId, liked: true })
  const user = await signedIn('Craig')
  await user.page.setViewportSize({ width: 375, height: 812 })
  await user.page.goto(`/movie-night/${night.id}`)
  // AL2 (#422): Feeling lucky is inside the one way to add a film, with one dealt as it opens.
  await user.page.getByRole('button', { name: 'Add a film' }).click()
  const sheet = user.page.getByRole('dialog', { name: 'Add a film' })
  await expect(sheet.getByRole('heading', { name: 'The Copper Lantern' })).toBeVisible()
  await user.page.screenshot({ path: testInfo.outputPath('aa6-night-375.png') })
  await sheet.getByRole('button', { name: 'Add The Copper Lantern' }).click()
  await expect(sheet).toBeHidden()
  await expect(user.page.getByText('The Copper Lantern is at the top of everyone’s list.')).toBeVisible()
  const top = user.page.getByRole('list', { name: 'Films to pick from' }).getByRole('listitem').first()
  await expect(top.getByRole('button', { name: 'Picked The Copper Lantern' })).toBeVisible()
  const after = await caller.get<{ items: { movieId: string | null; suggestionId: string; suggestedBy: string | null; myVote: boolean | null }[] }>(`/movie-night/${night.id}/candidates`)
  const chosen = after.items.filter((film) => film.movieId === movieId)
  expect(chosen).toHaveLength(1)
  expect(chosen[0]?.suggestionId).toBe(seed!.suggestionId)
  expect(chosen[0]?.myVote).toBe(true)
  expect(chosen[0]?.suggestedBy).toBe('Craig')
  // Nothing else on the shelf is from the 1930s.
  await user.page.getByRole('button', { name: 'Add a film' }).click()
  await expect(sheet.getByText('That’s every film on the shelf that fits this night.')).toBeVisible()
})
