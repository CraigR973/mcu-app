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

test.beforeEach(({ db }) => {
  db.sql('DELETE FROM movie_list_films')
  db.sql(FILMS.map((film) => `INSERT INTO movies (id,title,original_title,year,media_type,runtime_minutes,genres) VALUES (${sql(film.id)},${sql(film.title)},${sql(film.title)},1921,'film',94,'[{"id":18,"name":"Drama"}]'::jsonb);
    INSERT INTO collection_items (id,movie_id,formats,location,condition) VALUES (${sql(randomUUID())},${sql(film.id)},'["blu_ray"]'::jsonb,'Lounge','good');`).join('\n'))
})
test.afterEach(({ db }) => {
  // The films for good: a plain DELETE only moves a copy to the Trash.
  const ids = FILMS.map((film) => sql(film.id)).join(',')
  db.sql(`BEGIN; SET LOCAL app.permanent_delete = 'on';
    DELETE FROM movie_list_films;
    DELETE FROM watch_log WHERE movie_id IN (${ids});
    DELETE FROM collection_items WHERE movie_id IN (${ids});
    DELETE FROM movies WHERE id IN (${ids}); COMMIT`)
})

// AT2 (#474): one list for everybody, any film on it, upvoted by name, spent once watched.
test('AT2 everybody adds to one list, upvotes on it, and an upvote goes once the film is in your diary', async ({ signedIn, api }, testInfo) => {
  const craig = await api('Craig')
  const mark = await api('Mark')
  for (const film of [LONG, SALTMARSH]) await craig.post('/movie-list', { movieId: film.id })
  await mark.post('/movie-list', { movieId: SALTMARSH.id })
  await mark.post('/movie-list', { tmdbId: 1201, title: UNOWNED, year: 2014 })
  await mark.post('/movie-list', { movieId: WHISTLE.id })

  const { page } = await signedIn('Craig')
  await page.setViewportSize({ width: 390, height: 844 })
  await page.goto('/movie-night')
  const list = page.getByRole('list', { name: 'The list' })
  await expect(list.getByRole('listitem')).toHaveCount(4)
  // Most upvoted first.
  await expect(list.getByRole('listitem').first()).toContainText(SALTMARSH.title)
  await expect(list.getByRole('listitem').first()).toContainText('Upvoted by you and Mark')
  await expect(list.getByRole('listitem', { name: UNOWNED })).toContainText('Not on the shelf')
  const layout = await page.evaluate(() => ({
    sideways: document.documentElement.scrollWidth - innerWidth,
    cut: Array.from(document.querySelectorAll<HTMLElement>('ul[aria-labelledby="the-list"] *')).filter((el) => !el.classList.contains('sr-only') && getComputedStyle(el).overflow !== 'visible' && el.scrollWidth > el.clientWidth + 1).length,
  }))
  expect(layout).toEqual({ sideways: 0, cut: 0 })

  // Ideas stay folded, and none is on the list until it is added.
  await page.getByRole('button', { name: 'Stuck for ideas?' }).click()
  const ideas = page.getByRole('list', { name: 'Ideas from the shelf' })
  await expect(ideas.getByRole('listitem').first()).toBeVisible()
  await expect(list.getByRole('listitem')).toHaveCount(4)
  await ideas.getByRole('button', { name: /^Add / }).first().click()
  await expect(list.getByRole('listitem')).toHaveCount(5)

  await phoneShots(signedIn, 'Craig', 'at2-list', '/movie-night', {
    ready: async (shot) => { await expect(shot.getByRole('list', { name: 'The list' }).getByRole('listitem')).toHaveCount(5) },
    more: 1,
  }, testInfo)

  // Craig watches Saltmarsh and it reaches the diary: his upvote goes, Mark's stays.
  await craig.post('/watch-log', { movieId: SALTMARSH.id, watchedAt: new Date().toISOString().slice(0, 10) })
  await page.reload()
  const watched = list.getByRole('listitem', { name: SALTMARSH.title })
  await expect(watched).toContainText('Upvoted by Mark')
  await expect(watched.getByRole('button', { name: /^Upvote / })).toHaveAttribute('aria-pressed', 'false')

  // On a night, the list and its "Watch this", as a phone shows them.
  const markId = (await mark.get<{ id: string }>('/auth/me')).id
  const night = await craig.post<{ id: string }>('/movie-night', { userIds: [markId] })
  try {
    await phoneShots(signedIn, 'Craig', 'at2-night', `/movie-night/${night.id}`, {
      ready: async (shot) => { await expect(shot.getByRole('button', { name: /^Watch this tonight: / }).first()).toBeVisible() },
    }, testInfo)
  } finally {
    await craig.post(`/movie-night/${night.id}/end`, {})
  }
})
