import { randomUUID } from 'node:crypto'
import { phoneShots } from '../support/phone.ts'
import { expect, test } from '../support/test.ts'

const sql = (value: unknown) => `'${String(value).replaceAll("'", "''")}'`
// Three films of the spec's own, on the shelf.
const FILMS = [
  'The Remarkable and Entirely True Account of the Harbourmaster’s Daughter',
  'Saltmarsh',
  'Tin Whistle',
].map((title) => ({ id: randomUUID(), title }))
const [LONG, SALTMARSH, WHISTLE] = FILMS
const UNOWNED = 'Tidewater Almanac'
const WATCHLIST = 'Friday night horrors and other things to get round to'

const CLEAR = "DELETE FROM watchlists; UPDATE movie_night_sessions SET status = 'ended', ended_at_utc = timezone('utc', now()) WHERE status = 'open'"
test.beforeEach(({ db }) => {
  db.sql(CLEAR)
  db.sql(FILMS.map((film) => `INSERT INTO movies (id,title,original_title,year,media_type,runtime_minutes,genres) VALUES (${sql(film.id)},${sql(film.title)},${sql(film.title)},1921,'film',94,'[{"id":18,"name":"Drama"}]'::jsonb);
    INSERT INTO collection_items (id,movie_id,formats,location,condition) VALUES (${sql(randomUUID())},${sql(film.id)},'["blu_ray"]'::jsonb,'Lounge','good');`).join('\n'))
})
test.afterEach(({ db }) => {
  // The films for good: a plain DELETE only moves a copy to the Trash.
  const ids = FILMS.map((film) => sql(film.id)).join(',')
  db.sql(`BEGIN; SET LOCAL app.permanent_delete = 'on';
    ${CLEAR};
    DELETE FROM movie_list_films WHERE movie_id IN (${ids});
    DELETE FROM watch_log WHERE movie_id IN (${ids});
    DELETE FROM collection_items WHERE movie_id IN (${ids});
    DELETE FROM movies WHERE id IN (${ids}); COMMIT`)
})

// AU2 (#475): a watchlist with somebody, a list per night, and a past night copied.
test('AU2 a watchlist feeds a night’s own list, and the night is copied once it is over', async ({ signedIn, api }, testInfo) => {
  const craig = await api('Craig')
  const mark = await api('Mark')
  const markId = (await mark.get<{ id: string }>('/auth/me')).id
  const sideways = () => document.documentElement.scrollWidth - innerWidth

  // Craig makes a watchlist with Mark, on the screen.
  const { page } = await signedIn('Craig')
  await page.setViewportSize({ width: 390, height: 844 })
  await page.goto('/movie-night')
  await page.getByRole('button', { name: 'New watchlist' }).click()
  await page.getByLabel('Name').fill(WATCHLIST)
  await page.getByRole('checkbox', { name: 'Mark' }).check()
  await page.getByRole('button', { name: 'Make the watchlist' }).click()
  await expect(page).toHaveURL(/\/movie-night\/watchlists\/[0-9a-f-]{36}$/)
  const watchlistId = page.url().split('/').pop() as string
  for (const film of [LONG, SALTMARSH]) await craig.post('/movie-list', { watchlistId, movieId: film.id })
  await mark.post('/movie-list', { watchlistId, tmdbId: 1201, title: UNOWNED, year: 2014 })
  await page.reload()
  await expect(page.getByRole('list', { name: 'The list' }).getByRole('listitem')).toHaveCount(3)
  expect(await page.evaluate(sideways)).toBe(0)

  // A night has its own list: empty, until a film is added from the watchlist.
  const night = await craig.post<{ id: string }>('/movie-night', { userIds: [markId] })
  await page.goto(`/movie-night/${night.id}`)
  await expect(page.getByText('Nothing on the list yet')).toBeVisible()
  await page.getByRole('button', { name: `From ${WATCHLIST}` }).click()
  const theirs = page.getByRole('list', { name: `Films on ${WATCHLIST}` })
  await theirs.getByRole('button', { name: `Add film ${SALTMARSH.title}` }).click()
  await theirs.getByRole('button', { name: `Add film ${LONG.title}` }).click()
  const list = page.getByRole('list', { name: 'The list' })
  await expect(list.getByRole('listitem')).toHaveCount(2)
  await expect(theirs.getByText('Added')).toHaveCount(2)
  await mark.post('/movie-list', { nightId: night.id, movieId: SALTMARSH.id })
  await mark.post('/movie-list', { nightId: night.id, movieId: WHISTLE.id })
  await page.reload()
  await expect(list.getByRole('listitem')).toHaveCount(3)
  await expect(list.getByRole('listitem').first()).toContainText('Upvoted by you and Mark')
  expect(await page.evaluate(sideways)).toBe(0)

  await phoneShots(signedIn, 'Craig', 'au2-night', `/movie-night/${night.id}`, {
    ready: async (shot) => { await expect(shot.getByRole('list', { name: 'The list' }).getByRole('listitem')).toHaveCount(3) },
    more: 1,
  }, testInfo)
  await phoneShots(signedIn, 'Craig', 'au2-tab', '/movie-night', {
    ready: async (shot) => { await expect(shot.getByRole('link', { name: new RegExp(WATCHLIST) })).toBeVisible() },
  }, testInfo)
  await phoneShots(signedIn, 'Craig', 'au2-watchlist', `/movie-night/watchlists/${watchlistId}`, {
    ready: async (shot) => { await expect(shot.getByRole('list', { name: 'The list' }).getByRole('listitem')).toHaveCount(3) },
  }, testInfo)

  // It ends; Craig watches Saltmarsh. The past night still reads as it stood, and copies.
  await craig.post(`/movie-night/${night.id}/end`, {})
  await craig.post('/watch-log', { movieId: SALTMARSH.id, watchedAt: new Date().toISOString().slice(0, 10) })
  await page.goto(`/movie-night/${night.id}`)
  await expect(list.getByRole('listitem')).toHaveCount(3)
  await expect(list.getByRole('button', { name: /^Upvote / })).toHaveCount(0)
  await page.getByRole('button', { name: 'Copy to a new date' }).click()
  // Every film starts ticked; none, then all again.
  await expect(page.getByText('Films to bring: 3 of 3')).toBeVisible()
  await page.getByRole('button', { name: 'Select none' }).click()
  await expect(page.getByText('Films to bring: 0 of 3')).toBeVisible()
  await page.getByRole('button', { name: 'Select all' }).click()
  await page.getByRole('checkbox', { name: new RegExp(`^${SALTMARSH.title}`) }).uncheck()
  await page.getByRole('button', { name: 'Copy and ask Mark' }).click()
  await expect(page).not.toHaveURL(new RegExp(night.id))
  // The films came; nobody's upvote did.
  await expect(list.getByRole('listitem')).toHaveCount(2)
  await expect(list.getByText('No upvotes yet')).toHaveCount(2)
})
