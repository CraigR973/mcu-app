import { randomUUID } from 'node:crypto'
import type { Page } from '@playwright/test'
import { pushesTo, registerDevice } from '../support/push.ts'
import { expect, test } from '../support/test.ts'

const sql = (value: unknown) => `'${String(value).replaceAll("'", "''")}'`
const MOBILE = { width: 390, height: 844 }
// A film of the spec's own, on the shelf and in nobody's diary.
const FILM = { id: randomUUID(), title: 'The Salt Road' }

const heading = (page: Page) => page.getByRole('heading', { level: 1 })
const idOf = (page: Page) => new URL(page.url()).pathname.split('/').pop() ?? ''
/** The app's own frame stays put: nothing wider than the phone, and nothing under the frame. */
const frame = (page: Page) =>
  page.evaluate(() => ({
    sideways: document.documentElement.scrollWidth - innerWidth,
    under: document.documentElement.scrollHeight - innerHeight,
  }))
const STILL = { sideways: 0, under: 0 }

test.describe('AL5 before and after (#422)', () => {
  let nightId = ''

  test.beforeEach(({ db }) => {
    nightId = ''
    // A night an earlier case left open would lead the tab, and be offered on the film's page.
    db.sql(`UPDATE movie_night_sessions SET status = 'ended', ended_at_utc = timezone('utc', now()) WHERE status = 'open';
      INSERT INTO movies (id,title,original_title,year,media_type,runtime_minutes,genres) VALUES (${sql(FILM.id)},${sql(FILM.title)},${sql(FILM.title)},1908,'film',94,'[{"id":18,"name":"Drama"}]'::jsonb);
      INSERT INTO collection_items (id,movie_id,formats,location,condition) VALUES (${sql(randomUUID())},${sql(FILM.id)},'["blu_ray"]'::jsonb,'Lounge','good')`)
  })
  test.afterEach(({ db }) => {
    // The night, then the film for good: a plain DELETE only moves its copy to the Trash.
    db.sql(`BEGIN; SET LOCAL app.permanent_delete = 'on';
      ${nightId ? `DELETE FROM movie_night_sessions WHERE id = ${sql(nightId)};` : ''}
      DELETE FROM movie_night_suggestions WHERE movie_id = ${sql(FILM.id)};
      DELETE FROM watch_log WHERE movie_id = ${sql(FILM.id)};
      DELETE FROM collection_items WHERE movie_id = ${sql(FILM.id)};
      DELETE FROM movies WHERE id = ${sql(FILM.id)}; COMMIT`)
    expect(db.scalar(`SELECT count(*) FROM movies WHERE id = ${sql(FILM.id)}`)).toBe('0')
  })

  test('a film’s page starts a night with it on first, and the morning after Home asks, once, whether it was watched', async ({ signedIn, db }, testInfo) => {
    // With no night open, a film's page starts one, and says what becomes of the film.
    const craig = (await signedIn('Craig')).page
    await craig.setViewportSize(MOBILE)
    await craig.goto(`/movies/${FILM.id}`)
    await craig.getByRole('button', { name: 'Start a movie night' }).click()
    const sheet = craig.getByRole('dialog', { name: 'Start a movie night' })
    await expect(sheet.getByText(`${FILM.title} goes on it first, as your idea and your pick.`)).toBeVisible()
    await sheet.getByRole('checkbox', { name: 'Mark' }).check()
    await craig.screenshot({ path: testInfo.outputPath('al5-from-a-film-390.png') })
    await sheet.getByRole('button', { name: 'Start and ask Mark' }).click()
    await expect(craig).toHaveURL(/\/movie-night\/[0-9a-f-]{36}$/)
    nightId = idOf(craig)
    const path = `/movie-night/${nightId}`
    const first = craig.getByRole('list', { name: 'Films to pick from' }).getByRole('listitem').first()
    await expect(first).toContainText('Your idea')
    await expect(first.getByRole('button', { name: `Picked ${FILM.title}`, exact: true })).toHaveAttribute('aria-pressed', 'true')

    // Mark agrees, and settles on it.
    const mark = (await signedIn('Mark')).page
    await mark.setViewportSize(MOBILE)
    await mark.goto(path)
    await mark.getByRole('button', { name: `Pick ${FILM.title}`, exact: true }).click()
    await mark.getByRole('status').filter({ hasText: "It's a match" }).getByRole('button', { name: 'Watch this tonight' }).click()
    await expect(heading(mark)).toHaveText('Tonight’s film')

    // What is coming up leads the tab, by its film, and the way to start another comes after it.
    await mark.goto('/movie-night')
    const next = mark.getByRole('list', { name: 'Coming up' }).getByRole('link').first()
    await expect(next).toHaveAttribute('href', path)
    await expect(next).toContainText(FILM.title)
    await expect(next).toContainText('Tonight · with Craig')
    await expect(mark.getByRole('heading', { level: 2 }).nth(0)).toHaveText('Coming up')
    await expect(mark.getByRole('heading', { level: 2 }).nth(1)).toHaveText('Start a movie night')
    expect(await frame(mark)).toEqual(STILL)
    await mark.screenshot({ path: testInfo.outputPath('al5-coming-up-390.png') })

    // Nothing is logged by agreeing on a film. The next day, Home asks.
    const diaries = () => db.scalar(`SELECT coalesce(string_agg(p.display_name || ' ' || coalesce(w.personal_rating::text, 'unrated'), ', ' ORDER BY p.display_name), '')
      FROM watch_log w JOIN profiles p ON p.id = w.user_id WHERE w.movie_id = ${sql(FILM.id)} AND w.deleted_at IS NULL`)
    expect(diaries()).toBe('')
    db.sql(`UPDATE movie_night_sessions SET created_at = created_at - interval '30 hours', settled_at_utc = settled_at_utc - interval '30 hours' WHERE id = ${sql(nightId)}`)
    await craig.goto('/')
    const asked = craig.getByRole('region', { name: /Needs you/ }).getByRole('listitem').filter({ hasText: FILM.title })
    // "Last night", or its day when this runs in the small hours.
    await expect(asked.getByText(new RegExp(`^Did you watch ${FILM.title} (last night|on \\w{3} \\d{1,2} \\w{3}( \\d{4})?)\\?$`))).toBeVisible()
    await craig.screenshot({ path: testInfo.outputPath('al5-did-you-watch-390.png') })
    const yes = craig.getByRole('button', { name: 'Yes, log it for us both' })
    await yes.click()
    await expect(craig.getByText('Logged for you and Mark')).toBeFocused()
    expect(diaries()).toBe('Craig unrated, Mark unrated')

    // Undo takes back all of it, and asks again.
    await craig.getByRole('button', { name: 'Undo' }).click()
    await expect(yes).toBeFocused()
    expect(diaries()).toBe('')
    await yes.click()
    await craig.getByRole('group', { name: `Your rating for ${FILM.title}` }).getByRole('button', { name: '4 stars' }).click()
    await expect.poll(diaries).toBe('Craig 4.0, Mark unrated')
    expect(await frame(craig)).toEqual(STILL)
    await craig.screenshot({ path: testInfo.outputPath('al5-logged-390.png') })

    // Asked once: not of Mark, who was spoken for, nor of Craig again. Mark can still take it back.
    for (const page of [mark, craig]) {
      await page.goto('/')
      await expect(page.getByRole('region', { name: 'Featured film' }).or(page.getByRole('group', { name: 'Feeling lucky' })).first()).toBeVisible()
      await expect(page.getByText(/^Did you watch /)).toHaveCount(0)
    }
    await mark.goto(path)
    await expect(mark.getByText('Logged for you and Craig')).toBeVisible()
    await expect(mark.getByRole('button', { name: 'Undo' })).toBeVisible()

    // And the night is remembered by its film.
    await craig.goto('/movie-night')
    await expect(craig.getByRole('list', { name: 'Past nights' }).locator(`a[href="${path}"]`)).toContainText(/The Salt Road\d{1,2} \w{3}( \d{4})?, with Mark/)
    await craig.screenshot({ path: testInfo.outputPath('al5-past-nights-390.png') })
  })

  test('whoever started a planned night moves it or calls it off, and everyone is told', async ({ signedIn, api }, testInfo) => {
    const markPhone = await registerDevice(await api('Mark'), 'al5-mark')
    const told = () => pushesTo(markPhone).filter((push) => push.url === `/movie-night/${nightId}`).map((push) => push.title)
    // Next December, so it is always still to come.
    const year = String(new Date().getUTCFullYear() + 1)

    const craig = (await signedIn('Craig')).page
    await craig.setViewportSize(MOBILE)
    await craig.goto('/movie-night')
    await craig.getByRole('checkbox', { name: 'Mark' }).check()
    await craig.getByRole('button', { name: 'Pick a date' }).click()
    await craig.getByLabel('Date and time').fill(`${year}-12-01T20:30`)
    await craig.screenshot({ path: testInfo.outputPath('al5-pick-a-date-390.png') })
    await craig.getByRole('button', { name: 'Start and ask Mark' }).click()
    await expect(heading(craig)).toContainText(`1 Dec ${year} with Mark`)
    nightId = idOf(craig)
    const path = `/movie-night/${nightId}`

    // Mark can drop out of it, and cannot move it.
    const mark = (await signedIn('Mark')).page
    await mark.setViewportSize(MOBILE)
    await mark.goto(path)
    await expect(heading(mark)).toHaveText(new RegExp(`^Craig wants a film for \\w{3} 1 Dec ${year}$`))
    await expect(mark.getByRole('button', { name: 'Move it' })).toHaveCount(0)
    await mark.getByRole('button', { name: 'Can’t make it' }).click()
    await expect(heading(mark)).toHaveText(new RegExp(`^You can’t make it on \\w{3} 1 Dec ${year}$`))

    // Another time asks Mark again.
    await craig.getByRole('button', { name: 'Move it' }).click()
    const move = craig.getByRole('dialog', { name: 'Move it to another time' })
    await move.getByLabel('When?').fill(`${year}-12-08T19:00`)
    await craig.screenshot({ path: testInfo.outputPath('al5-move-390.png') })
    await move.getByRole('button', { name: new RegExp(`^Move it to \\w{3} 8 Dec ${year}, 19:00$`) }).click()
    await expect(move).toBeHidden()
    await expect(heading(craig)).toContainText(`8 Dec ${year} with Mark`)
    // A push names the day alone, where the screens add a year that is not this one.
    await expect.poll(() => told().at(-1)).toMatch(/^Movie night moved to \w{3} 8 Dec$/)
    await mark.goto(path)
    await expect(heading(mark)).toHaveText(new RegExp(`^Craig wants a film for \\w{3} 8 Dec ${year}$`))

    // Calling it off says who it is for, and is asked before it is done.
    await craig.getByRole('button', { name: 'End it for everyone' }).click()
    const end = craig.getByRole('dialog', { name: 'Call it off for everyone?' })
    await expect(end.getByText('Mark is told it’s off.')).toBeVisible()
    await craig.screenshot({ path: testInfo.outputPath('al5-call-it-off-390.png') })
    await end.getByRole('button', { name: 'Keep it' }).click()
    await expect(end).toBeHidden()
    await craig.getByRole('button', { name: 'End it for everyone' }).click()
    await end.getByRole('button', { name: 'Call it off' }).click()
    await expect(craig.getByText('Movie night · this one was called off')).toBeVisible()
    await expect.poll(() => told().at(-1)).toBe('Craig called off movie night')

    await craig.goto('/movie-night')
    const fold = craig.locator('details').filter({ hasText: /^Nights with no film \(\d+\)/ })
    await fold.getByText(/^Nights with no film/).click()
    await expect(fold.locator(`a[href="${path}"]`)).toContainText('Called off')
  })
})
