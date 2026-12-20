import { randomUUID } from 'node:crypto'
import { expect, test } from '../support/test.ts'

const sql = (value: unknown) => `'${String(value).replaceAll("'", "''")}'`
const noSidewaysScroll = (page: import('@playwright/test').Page) =>
  page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)

// AE10 (#355): movie night that reaches a match, against the real API on Postgres. Craig starts
// a night for Mark with filters (A, B); Mark sees how far Craig has got (C); they add the same
// film, and the match says where the disc is (D). Since AL5 (#422) it is logged for both by a yes
// the morning after, never on the night. A film of the spec's own,
// a 4K horror under two hours on the Lounge's shelf, is the match; it and its viewings are
// removed for good after, so later cases' counts hold. Rows go only into the harness's
// disposable Postgres.
test('AE10 a night started for Mark reaches a match that says the shelf, and is logged for both the morning after, at 375 px', async ({ signedIn, db }, testInfo) => {
  const film = { id: randomUUID(), title: 'Matinee For Two' }
  db.sql(`INSERT INTO movies (id,title,original_title,year,media_type,runtime_minutes,genres) VALUES (${sql(film.id)},${sql(film.title)},${sql(film.title)},2004,'film',98,'[{"id":27,"name":"Horror"}]'::jsonb);
    INSERT INTO collection_items (id,movie_id,formats,location,condition) VALUES (${sql(randomUUID())},${sql(film.id)},'["4k_uhd"]'::jsonb,'Lounge','good');`)
  let nightId: string | null = null
  try {
    const craig = await signedIn('Craig')
    await craig.page.setViewportSize({ width: 375, height: 812 })
    await craig.page.goto('/movie-night')
    // A: who is watching, nobody ticked until ticked. B: the filters in place of the year box.
    await expect(craig.page.getByText('Nothing older than')).toHaveCount(0)
    await craig.page.getByRole('checkbox', { name: 'Mark' }).check()
    // AL5 (#422): behind "Narrow it down", which says what is on once it is closed again.
    await craig.page.getByRole('button', { name: 'Narrow it down Any film' }).click()
    await craig.page.getByRole('checkbox', { name: 'Under two hours' }).check()
    await craig.page.getByRole('checkbox', { name: '4K' }).check()
    await craig.page.getByRole('combobox', { name: 'Genre' }).selectOption('Horror')
    expect(await noSidewaysScroll(craig.page)).toBe(true)
    await craig.page.screenshot({ path: testInfo.outputPath('ae10-start-craig-light-375.png'), fullPage: true })
    await craig.page.getByRole('button', { name: 'Narrow it down Under two hours, 4K, Horror' }).click()
    await expect(craig.page.getByRole('checkbox', { name: '4K' })).toHaveCount(0)
    await craig.page.getByRole('button', { name: 'Start and ask Mark' }).click()
    await expect(craig.page).toHaveURL(/\/movie-night\/[0-9a-f-]{36}$/)
    nightId = new URL(craig.page.url()).pathname.split('/').pop() ?? null
    await expect(craig.page.getByRole('heading', { level: 1 })).toHaveText('Tonight with Mark')

    // B: ten at most, each saying why, under the filters it started with.
    const shelf = craig.page.getByRole('list', { name: 'Films to pick from' })
    await expect(craig.page.getByText(/^\w+ horror films? from the shelf, under two hours, in 4K\./)).toBeVisible()
    expect(await shelf.getByRole('button', { name: /^Pick / }).count()).toBeLessThanOrEqual(10)
    const row = shelf.getByRole('listitem').filter({ hasText: film.title })
    await expect(row).toContainText('In nobody’s diary')
    await row.getByRole('button', { name: `Pick ${film.title}` }).click()
    await expect(craig.page.getByRole('list', { name: 'Who’s in' }).getByRole('listitem').first()).toContainText('1 picked')

    // C: Mark sees how far Craig has got, never which film.
    const mark = await signedIn('Mark')
    await mark.page.setViewportSize({ width: 375, height: 812 })
    await mark.page.goto(`/movie-night/${String(nightId)}`)
    await expect(mark.page.getByRole('list', { name: 'Who’s in' }).getByRole('listitem').filter({ hasText: 'Craig' })).toContainText('1 picked')
    await expect(mark.page.getByRole('button', { name: `Pick ${film.title}` })).toHaveAttribute('aria-pressed', 'false')
    expect(await noSidewaysScroll(mark.page)).toBe(true)
    await mark.page.screenshot({ path: testInfo.outputPath('ae10-progress-mark-light-375.png') })

    // D: the match says where the disc is and how long. Since AL4 (#422) it asks which film it is
    // to be, and since AL5 nothing is logged on the night.
    await mark.page.getByRole('button', { name: `Pick ${film.title}` }).click()
    const card = mark.page.getByRole('status').filter({ hasText: "It's a match" })
    await expect(card).toBeVisible()
    await expect(card).toContainText('1h 38m')
    await expect(card.getByRole('list', { name: 'Where the disc is' })).toContainText('Lounge')
    await card.scrollIntoViewIfNeeded()
    await mark.page.screenshot({ path: testInfo.outputPath('ae10-match-mark-light-375.png') })
    await card.getByRole('button', { name: 'Watch this tonight' }).click()
    await expect(mark.page.getByRole('heading', { level: 1 })).toHaveText('Tonight’s film')
    await expect(mark.page.getByRole('button', { name: /log it/i })).toHaveCount(0)
    const viewings = () => db.scalar(`SELECT count(*) FROM watch_log WHERE movie_id = ${sql(film.id)} AND letterboxd_viewing_id IS NULL AND deleted_at IS NULL`)
    expect(viewings()).toBe('0')
    await mark.page.screenshot({ path: testInfo.outputPath('ae10-settled-mark-light-375.png') })

    // The morning after, one yes logs it for both, once.
    db.sql(`UPDATE movie_night_sessions SET created_at = created_at - interval '30 hours', settled_at_utc = settled_at_utc - interval '30 hours' WHERE id = ${sql(nightId)}`)
    await mark.page.goto(`/movie-night/${String(nightId)}`)
    await expect(mark.page.getByRole('heading', { level: 2, name: new RegExp(`^Did you watch ${film.title} (last night|on \\w{3} \\d{1,2} \\w{3}( \\d{4})?)\\?$`) })).toBeVisible()
    await mark.page.getByRole('button', { name: 'Yes, log it for us both' }).click()
    await expect(mark.page.getByText('Logged for you and Craig')).toBeVisible()
    expect(viewings()).toBe('2')
    expect(await noSidewaysScroll(mark.page)).toBe(true)
    await mark.page.screenshot({ path: testInfo.outputPath('ae10-logged-mark-light-375.png') })

    // The same night in the dark theme, from Craig's side: the film remembered, already logged.
    const dark = await signedIn('Craig')
    await dark.page.setViewportSize({ width: 375, height: 812 })
    await dark.context.addInitScript(value => localStorage.setItem('mcu-theme', value), 'dark')
    await dark.page.goto(`/movie-night/${String(nightId)}`)
    await expect(dark.page.getByRole('heading', { level: 2, name: film.title })).toBeVisible()
    await expect(dark.page.getByText('Logged for you and Mark')).toBeVisible()
    expect(await noSidewaysScroll(dark.page)).toBe(true)
    await dark.page.screenshot({ path: testInfo.outputPath('ae10-logged-craig-dark-375.png') })
    await dark.page.goto('/movie-night')
    await expect(dark.page.getByRole('checkbox', { name: 'Mark' })).toBeVisible()
    await dark.page.screenshot({ path: testInfo.outputPath('ae10-start-craig-dark-375.png'), fullPage: true })
  } finally {
    // The night first (its suggestion names the film), then the film's viewings, copy and row,
    // the copy for good: a plain DELETE only moves it to the Trash (migration 013's trigger).
    if (nightId) db.sql(`DELETE FROM movie_night_sessions WHERE id = ${sql(nightId)}`)
    db.sql(`BEGIN; SET LOCAL app.permanent_delete = 'on';
      DELETE FROM movie_night_suggestions WHERE movie_id = ${sql(film.id)};
      DELETE FROM watch_log WHERE movie_id = ${sql(film.id)};
      DELETE FROM collection_items WHERE movie_id = ${sql(film.id)};
      DELETE FROM movies WHERE id = ${sql(film.id)}; COMMIT`)
    expect(db.scalar(`SELECT count(*) FROM movies WHERE id = ${sql(film.id)}`)).toBe('0')
  }
})

// E: a night nobody touched closes two days after it started, and keeps its list.
test('AE10 a night nobody touched for two days closes itself when nights are read', async ({ api, db, signedIn }) => {
  const craig = await api('Craig')
  const craigId = (await craig.get<{ id: string }>('/auth/me')).id
  const night = randomUUID()
  db.sql(`INSERT INTO movie_night_sessions (id,created_by,invite_token,filters,status,created_at,updated_at) VALUES (${sql(night)},${sql(craigId)},${sql(randomUUID())},'{}'::jsonb,'open',now() - interval '3 days',now() - interval '3 days');
    INSERT INTO movie_night_participants (id,session_id,user_id) VALUES (${sql(randomUUID())},${sql(night)},${sql(craigId)});`)
  try {
    await craig.get('/movie-night')
    expect(db.scalar(`SELECT status FROM movie_night_sessions WHERE id = ${sql(night)}`)).toBe('ended')
    // Closed when it became due, not when it was noticed. A count, not a boolean: the harness
    // reads a boolean back as "True", not psql's "t".
    expect(db.scalar(`SELECT count(*) FROM movie_night_sessions WHERE id = ${sql(night)} AND ended_at_utc = created_at + interval '2 days'`)).toBe('1')
    const { page } = await signedIn('Craig')
    await page.goto(`/movie-night/${night}`)
    await expect(page.getByText(/this one has ended/)).toBeVisible()
  } finally {
    db.sql(`DELETE FROM movie_night_sessions WHERE id = ${sql(night)}`)
  }
})
