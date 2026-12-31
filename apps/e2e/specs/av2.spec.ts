import { randomUUID } from 'node:crypto'
import { phoneShots } from '../support/phone.ts'
import { expect, test } from '../support/test.ts'

const sql = (value: unknown) => `'${String(value).replaceAll("'", "''")}'`
// Three films of the spec's own, on the shelf.
const FILMS = ['Lantern Slide', 'Copper Weather', 'Ninth Wave'].map((title) => ({ id: randomUUID(), title }))
const [LANTERN, COPPER, NINTH] = FILMS
const WATCHLIST = 'Sunday matinees'

const CLEAR = "DELETE FROM notifications WHERE dedupe_key LIKE 'watchlist-added:%'; DELETE FROM watchlists; UPDATE movie_night_sessions SET status = 'ended', ended_at_utc = timezone('utc', now()) WHERE status = 'open'"
test.beforeEach(({ db }) => {
  db.sql(CLEAR)
  db.sql(FILMS.map((film) => `INSERT INTO movies (id,title,original_title,year,media_type,runtime_minutes,genres) VALUES (${sql(film.id)},${sql(film.title)},${sql(film.title)},1921,'film',94,'[{"id":18,"name":"Drama"}]'::jsonb);
    INSERT INTO collection_items (id,movie_id,formats,location,condition) VALUES (${sql(randomUUID())},${sql(film.id)},'["blu_ray"]'::jsonb,'Lounge','good');`).join('\n'))
})
test.afterEach(({ db }) => {
  const ids = FILMS.map((film) => sql(film.id)).join(',')
  db.sql(`BEGIN; SET LOCAL app.permanent_delete = 'on';
    ${CLEAR};
    DELETE FROM movie_night_suggestions WHERE movie_id IN (${ids});
    DELETE FROM movie_list_films WHERE movie_id IN (${ids});
    DELETE FROM collection_items WHERE movie_id IN (${ids});
    DELETE FROM movies WHERE id IN (${ids}); COMMIT`)
})

// AV2 (#479): the film a night came to stays behind, and a copied film nobody wants comes off.
test('AV2 a copy leaves out the film that was watched, and one nobody wants is taken off', async ({ signedIn, api }, testInfo) => {
  const craig = await api('Craig')
  const markId = (await (await api('Mark')).get<{ id: string }>('/auth/me')).id
  const night = await craig.post<{ id: string }>('/movie-night', { userIds: [markId] })
  for (const film of FILMS) await craig.post('/movie-list', { nightId: night.id, movieId: film.id })
  const listed = await craig.get<{ items: { id: string; title: string }[] }>(`/movie-list?nightId=${night.id}`)
  await craig.post(`/movie-night/${night.id}/settle`, { filmId: listed.items.find((film) => film.title === LANTERN.title)?.id })
  await craig.post(`/movie-night/${night.id}/end`, {})

  const { page } = await signedIn('Craig')
  await page.setViewportSize({ width: 390, height: 844 })
  await page.goto(`/movie-night/${night.id}`)
  await expect(page.getByRole('list', { name: 'The list' }).getByRole('listitem')).toHaveCount(3)
  await page.getByRole('button', { name: 'Copy to a new date' }).click()
  await expect(page.getByText('Films to bring: 2 of 2')).toBeVisible()
  await page.getByRole('button', { name: 'Copy and ask Mark' }).click()
  await expect(page).not.toHaveURL(new RegExp(night.id))
  const list = page.getByRole('list', { name: 'The list' })
  await expect(list.getByRole('listitem')).toHaveCount(2)
  await expect(list).not.toContainText(LANTERN.title)
  const copied = page.url()

  await page.getByRole('button', { name: `Upvote ${NINTH.title}, 0 so far` }).click()
  await expect(page.getByRole('button', { name: `Remove ${NINTH.title}` })).toHaveCount(0)
  await phoneShots(signedIn, 'Craig', 'av2-copied', new URL(copied).pathname, {
    ready: async (shot) => { await expect(shot.getByRole('button', { name: `Remove ${COPPER.title}` })).toBeVisible() },
  }, testInfo)
  await page.getByRole('button', { name: `Remove ${COPPER.title}` }).click()
  await page.getByRole('button', { name: 'Remove for everyone' }).click()
  await expect(list.getByRole('listitem')).toHaveCount(1)
  await expect(list).toContainText(NINTH.title)
})

// Between midnight and six a night is still on: a film's page adds to it.
test('AV2 at half past midnight the evening’s night is still coming up', async ({ signedIn, api, db }, testInfo) => {
  const craig = await api('Craig')
  // Planned for this evening, or in a minute when that has nearly gone.
  const planned = new Date(Math.max(Date.now() + 60_000, new Date().setUTCHours(21, 0, 0, 0)))
  const small = new Date(planned)
  small.setUTCHours(0, 30, 0, 0)
  if (small <= planned) small.setUTCDate(small.getUTCDate() + 1)
  const night = await craig.post<{ id: string }>('/movie-night', { userIds: [], plannedStart: planned.toISOString() })
  const atHalfPast = async (page: import('@playwright/test').Page) => { await page.clock.setFixedTime(small) }

  const { page } = await signedIn('Craig')
  await page.setViewportSize({ width: 390, height: 844 })
  await atHalfPast(page)
  await page.goto('/movie-night')
  const coming = page.getByRole('list', { name: 'Coming up' })
  await expect(coming.getByRole('link')).toHaveCount(1)
  await expect(coming).toContainText('Tonight')
  await page.goto(`/movies/${COPPER.id}`)
  await page.getByRole('button', { name: 'Add to movie night' }).click()
  await expect(page.getByText(/^Added to the movie night: Tonight/)).toBeVisible()
  expect((await craig.get<{ total: number }>(`/movie-list?nightId=${night.id}`)).total).toBe(1)

  // And one started now says when it closes.
  await phoneShots(signedIn, 'Craig', 'av2-small-hours', '/movie-night', {
    prepare: atHalfPast,
    ready: async (shot) => {
      // The nights arrive after the page and push the button down: a tap aimed before then misses.
      await expect(shot.getByRole('list', { name: 'Coming up' })).toBeVisible()
      await shot.getByRole('button', { name: 'Plan a night' }).click()
      await expect(shot.getByText('A night started now closes at six this morning. For this evening, pick a date.')).toBeVisible()
    },
  }, testInfo)
  await page.goto(`/movie-night/${night.id}`)
  await expect(page.getByText(/This night closes at six this morning\./)).toBeVisible()
  db.sql(CLEAR)
})

// A night from before nights had lists shows what people put forward, and copies.
test('AV2 a night from before lists still has its films', async ({ signedIn, api, db }, testInfo) => {
  const craig = await api('Craig')
  const { id: craigId } = await craig.get<{ id: string }>('/auth/me')
  const night = await craig.post<{ id: string }>('/movie-night', { userIds: [] })
  const put = (film: { id: string; title: string }, by: string) => `INSERT INTO movie_night_suggestions (id,session_id,suggested_by,movie_id,title,created_at_utc) VALUES (${sql(randomUUID())},${sql(night.id)},${by},${sql(film.id)},${sql(film.title)},timezone('utc', now()) - interval '60 days');`
  // The last was dealt by the app: nobody put it forward.
  db.sql(`${put(COPPER, sql(craigId))} ${put(NINTH, sql(craigId))} ${put(LANTERN, 'NULL')}
    UPDATE movie_night_sessions SET status = 'ended', created_at = timezone('utc', now()) - interval '60 days', ended_at_utc = timezone('utc', now()) - interval '59 days' WHERE id = ${sql(night.id)}`)

  await phoneShots(signedIn, 'Craig', 'av2-old-night', `/movie-night/${night.id}`, {
    ready: async (shot) => { await expect(shot.getByRole('list', { name: 'The list' }).getByRole('listitem')).toHaveCount(2) },
  }, testInfo)
  const { page } = await signedIn('Craig')
  await page.goto(`/movie-night/${night.id}`)
  await expect(page.getByRole('list', { name: 'The list' })).not.toContainText(LANTERN.title)
  await page.getByRole('button', { name: 'Copy to a new date' }).click()
  await expect(page.getByText('Films to bring: 2 of 2')).toBeVisible()
  await page.getByRole('button', { name: 'Copy the night' }).click()
  await expect(page).not.toHaveURL(new RegExp(night.id))
  await expect(page.getByText('No upvotes yet')).toHaveCount(2)
})

// Put on a watchlist: a line on Home until it is opened. Then its maker leaves, and it is Mark's.
test('AV2 a watchlist says so on Home, and anybody can leave it', async ({ signedIn, api }, testInfo) => {
  const craig = await api('Craig')
  const markId = (await (await api('Mark')).get<{ id: string }>('/auth/me')).id
  const made = await craig.post<{ id: string }>('/watchlists', { name: WATCHLIST, userIds: [markId] })
  const address = `/movie-night/watchlists/${made.id}`

  await phoneShots(signedIn, 'Mark', 'av2-home', '/', {
    ready: async (shot) => { await expect(shot.getByText(`You were added to ${WATCHLIST}`)).toBeVisible() },
  }, testInfo)
  const { page: mark } = await signedIn('Mark')
  await mark.goto('/')
  await mark.getByRole('link', { name: new RegExp(`You were added to ${WATCHLIST}`) }).click()
  await expect(mark).toHaveURL(new RegExp(`${made.id}$`))
  await expect(mark.getByRole('button', { name: 'Name and people' })).toHaveCount(0)
  await mark.goto('/')
  await expect(mark.getByRole('heading', { level: 1 })).toBeVisible()
  await expect(mark.getByText(`You were added to ${WATCHLIST}`)).toHaveCount(0)

  await phoneShots(signedIn, 'Craig', 'av2-leave', address, {
    ready: async (shot) => {
      await expect(shot.getByText('Nothing on the list yet')).toBeVisible()
      await shot.getByRole('button', { name: 'Leave this watchlist' }).click()
      const leave = shot.getByRole('button', { name: `Leave ${WATCHLIST}` })
      await expect(leave).toBeVisible()
      await leave.scrollIntoViewIfNeeded()
    },
  }, testInfo)
  const { page } = await signedIn('Craig')
  await page.goto(address)
  await expect(page.getByText('Nothing on the list yet')).toBeVisible()
  await page.getByRole('button', { name: 'Leave this watchlist' }).click()
  await page.getByRole('button', { name: `Leave ${WATCHLIST}` }).click()
  await expect(page).toHaveURL(/\/movie-night$/)
  await expect(page.getByRole('link', { name: new RegExp(WATCHLIST) })).toHaveCount(0)

  await mark.goto(address)
  await expect(mark.getByRole('button', { name: 'Name and people' })).toBeVisible()
})
