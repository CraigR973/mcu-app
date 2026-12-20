import { randomUUID } from 'node:crypto'
import type { Page } from '@playwright/test'
import { pushesTo, registerDevice } from '../support/push.ts'
import { expect, test } from '../support/test.ts'

const sql = (value: unknown) => `'${String(value).replaceAll("'", "''")}'`
const MOBILE = { width: 390, height: 844 }
// Six films of the spec's own, and the only ones from the 1910s: what the nights below deal.
const FILMS = ['Quarry Lane', 'The Tin Orchard', 'Candlemas', 'Low Water', 'A Kite for Nell', 'Sixpenny Moon'].map((title) => ({ id: randomUUID(), title }))
const [QUARRY, ORCHARD, CANDLEMAS, LOW_WATER] = FILMS.map((film) => film.title)

const person = (page: Page, name: string) => page.getByRole('list', { name: 'Who’s in' }).getByRole('listitem').filter({ hasText: name })
const heading = (page: Page) => page.getByRole('heading', { level: 1 })
const pick = (page: Page, title: string) => page.getByRole('button', { name: `Pick ${title}`, exact: true }).click()
/** The app's own frame stays put: nothing wider than the phone, and nothing under the frame to
 *  scroll to, which used to take the top bar off the screen. */
const frame = (page: Page) =>
  page.evaluate(() => ({
    sideways: document.documentElement.scrollWidth - innerWidth,
    under: document.documentElement.scrollHeight - innerHeight,
    bar: Math.round(document.querySelector('header[aria-label="Top bar"]')!.getBoundingClientRect().top),
  }))
const STILL = { sideways: 0, under: 0, bar: 0 }

test.describe('AL4 who’s in (#422)', () => {
  let nightId: string | null = null

  test.beforeEach(({ db }) => {
    nightId = null
    db.sql(FILMS.map((film, n) => `INSERT INTO movies (id,title,original_title,year,media_type,runtime_minutes,genres) VALUES (${sql(film.id)},${sql(film.title)},${sql(film.title)},${String(1910 + n)},'film',${String(80 + n)},'[{"id":18,"name":"Drama"}]'::jsonb);
      INSERT INTO collection_items (id,movie_id,formats,location,condition) VALUES (${sql(randomUUID())},${sql(film.id)},'["blu_ray"]'::jsonb,'Lounge','good');`).join('\n'))
  })
  test.afterEach(({ db }) => {
    // The night, then the films for good: a plain DELETE only moves a copy to the Trash.
    const ids = FILMS.map((film) => sql(film.id)).join(',')
    db.sql(`BEGIN; SET LOCAL app.permanent_delete = 'on';
      ${nightId ? `DELETE FROM movie_night_sessions WHERE id = ${sql(nightId)};` : ''}
      DELETE FROM movie_night_suggestions WHERE movie_id IN (${ids});
      DELETE FROM watch_log WHERE movie_id IN (${ids});
      DELETE FROM collection_items WHERE movie_id IN (${ids});
      DELETE FROM movies WHERE id IN (${ids}); COMMIT`)
    expect(db.scalar(`SELECT count(*) FROM movies WHERE id IN (${ids})`)).toBe('0')
  })

  test('a match does not wait for somebody who never opens it, and one tap settles which film', async ({ signedIn, api, db }, testInfo) => {
    const craigApi = await api('Craig')
    const markApi = await api('Mark')
    const [markId, samId] = await Promise.all([markApi, await api('Sam')].map(async (caller) => (await caller.get<{ id: string }>('/auth/me')).id))
    db.sql(`DELETE FROM push_subscriptions WHERE user_id = ${sql(samId)}`)
    const markPhone = await registerDevice(markApi, 'al4-mark')
    // Only somebody with a phone is promised they'll be told.
    await registerDevice(craigApi, 'al4-craig')
    nightId = (await craigApi.post<{ id: string }>('/movie-night', { filters: { decadeFrom: 1910, decadeTo: 1919 }, userIds: [markId, samId] })).id
    const path = `/movie-night/${nightId}`
    const told = (title: RegExp) => pushesTo(markPhone).filter((push) => push.url === path && title.test(String(push.title)))

    // Craig picks two and is done: what that did, and who has not looked.
    const craig = (await signedIn('Craig')).page
    await craig.setViewportSize(MOBILE)
    await craig.goto(path)
    await pick(craig, QUARRY)
    await pick(craig, ORCHARD)
    await craig.getByRole('button', { name: 'I’m done 2 picked' }).click()
    await expect(heading(craig)).toHaveText('That’s you done')
    await expect(heading(craig)).toBeFocused()
    await expect(craig.getByText('You picked 2. You’ll be told the moment there’s a match.')).toBeVisible()
    await expect(craig.getByText('Mark and Sam haven’t opened it yet.')).toBeVisible()
    await expect(craig.getByRole('list', { name: 'Your picks' }).getByRole('listitem')).toHaveCount(2)
    await craig.screenshot({ path: testInfo.outputPath('al4-done-390.png') })

    // Mark is asked in so many words, and can see that Craig has finished, not what he picked.
    const mark = (await signedIn('Mark')).page
    await mark.setViewportSize(MOBILE)
    await mark.goto(path)
    await expect(heading(mark)).toHaveText('Craig wants a film for tonight')
    await expect(person(mark, 'Craig')).toContainText('2 picked')
    await expect(person(mark, 'Craig')).toContainText('done')
    await expect(mark.getByRole('button', { name: /^Picked / })).toHaveCount(0)
    expect(await frame(mark)).toEqual(STILL)
    await mark.screenshot({ path: testInfo.outputPath('al4-asked-390.png') })

    // The two who are in agree on two films, and Sam, who never looked, holds nobody up.
    await pick(mark, QUARRY)
    const card = mark.getByRole('status').filter({ hasText: "It's a match" })
    await expect(card).toContainText('You and Craig both picked')
    await expect(card).toContainText('Sam hasn’t opened it yet.')
    await mark.getByRole('button', { name: 'Keep picking' }).click()
    await expect(mark.getByRole('button', { name: `You matched on ${QUARRY}` })).toBeVisible()
    expect(await frame(mark)).toEqual(STILL)
    await pick(mark, ORCHARD)
    await expect(card).toContainText(ORCHARD)
    await mark.screenshot({ path: testInfo.outputPath('al4-match-390.png') })

    // Every one of them is there for Craig, who settles on the one he taps.
    await craig.goto(path)
    await craig.getByRole('list', { name: 'You agreed on this too' }).getByRole('button').click()
    const settle = craig.getByRole('status').filter({ hasText: "It's a match" })
    const film = (await settle.innerText()).includes(QUARRY) ? QUARRY : ORCHARD
    await settle.getByRole('button', { name: 'Watch this tonight' }).click()
    await expect(heading(craig)).toHaveText('Tonight’s film')
    await expect(craig.getByRole('heading', { level: 2, name: film })).toBeVisible()
    const who = craig.getByRole('region', { name: 'Who’s in' })
    await expect(who.getByRole('listitem').filter({ hasText: 'Mark' })).toContainText('In')
    await expect(who.getByRole('listitem').filter({ hasText: 'Sam' })).toContainText('Not told yet')
    await expect(who.getByText('Mark has been told. Picking is closed, and tomorrow the app asks if you watched it.')).toBeVisible()
    expect(await frame(craig)).toEqual(STILL)
    await craig.screenshot({ path: testInfo.outputPath('al4-settled-390.png') })

    // Mark is told once, finds it closed, and can open it again.
    await expect.poll(() => told(/^Tonight's film/).map((push) => push.title)).toEqual([`Tonight's film: ${film}`])
    await expect(markApi.post(`${path}/votes`, { suggestionId: db.scalar(`SELECT id FROM movie_night_suggestions WHERE session_id = ${sql(nightId)} LIMIT 1`), liked: true })).rejects.toThrow(/409/)
    await mark.goto(path)
    await expect(mark.getByText('Craig settled on it. Picking is closed, and tomorrow the app asks if you watched it.')).toBeVisible()
    await mark.getByRole('button', { name: 'Choose another film' }).click()
    await expect(card).toBeVisible()
    expect(told(/^Tonight's film/)).toHaveLength(1)
  })

  test('no is said from Home and taken back there, and with nothing agreed the closest films say who picked them', async ({ signedIn, api }, testInfo) => {
    const craigApi = await api('Craig')
    const markId = (await (await api('Mark')).get<{ id: string }>('/auth/me')).id
    nightId = (await craigApi.post<{ id: string }>('/movie-night', { filters: { decadeFrom: 1910, decadeTo: 1919 }, userIds: [markId] })).id
    const path = `/movie-night/${nightId}`

    const mark = (await signedIn('Mark')).page
    await mark.setViewportSize(MOBILE)
    await mark.goto('/')
    const invite = mark.getByRole('region', { name: /Needs you/ }).getByRole('listitem').filter({ hasText: /Craig (asked you|can see)/ })
    await invite.getByRole('button', { name: 'Can’t make it' }).click()
    await expect(invite).toContainText('Craig can see you can’t make it tonight.')
    await mark.screenshot({ path: testInfo.outputPath('al4-home-no-390.png') })

    const craig = (await signedIn('Craig')).page
    await craig.setViewportSize(MOBILE)
    await craig.goto(path)
    await expect(heading(craig)).toHaveText('Tonight, just you so far')
    await expect(person(craig, 'Mark')).toContainText('Can’t make it')

    await invite.getByRole('button', { name: 'Undo' }).click()
    await invite.getByRole('link', { name: 'Pick films' }).click()
    await pick(mark, CANDLEMAS)
    await mark.getByRole('button', { name: 'I’m done 1 picked' }).click()
    await expect(heading(mark)).toHaveText('That’s you done')

    // Nobody's picks are the others' to see until everyone who is in has finished (#186).
    const before = await (await api('Craig')).get<{ closest: unknown; people: { displayName: string; added: number }[] }>(path)
    expect(before.closest).toBeNull()
    expect(JSON.stringify(before)).not.toContain(CANDLEMAS)
    await craig.goto(path)
    await expect(heading(craig)).toHaveText('Tonight with Mark')
    await pick(craig, LOW_WATER)
    await craig.getByRole('button', { name: 'I’m done 1 picked' }).click()
    await expect(heading(craig)).toHaveText('No match yet')
    const closest = craig.getByRole('list', { name: 'The films that came closest' }).getByRole('listitem')
    await expect(closest).toHaveCount(2)
    await expect(closest.filter({ hasText: CANDLEMAS })).toContainText('Mark picked it')
    await expect(closest.filter({ hasText: LOW_WATER })).toContainText('You picked it')
    expect(await frame(craig)).toEqual(STILL)
    await craig.screenshot({ path: testInfo.outputPath('al4-closest-390.png') })

    // Any of them can still be the one.
    await craig.getByRole('button', { name: `Watch this tonight: ${CANDLEMAS}` }).click()
    await expect(craig.getByRole('heading', { level: 2, name: CANDLEMAS })).toBeVisible()
    await mark.goto(path)
    await expect(heading(mark)).toHaveText('Tonight’s film')
    await mark.getByRole('button', { name: 'Can’t make it' }).click()
    await expect(mark.getByText('You said you can’t make it tonight.')).toBeVisible()
    await craig.goto(path)
    await expect(craig.getByRole('region', { name: 'Who’s in' }).getByRole('listitem').filter({ hasText: 'Mark' })).toContainText('Can’t make it')
  })

  test('somebody who turns notifications on is believed at once, and nobody is promised word their phone won’t bring (#429)', async ({ signedIn, api, db }, testInfo) => {
    const samApi = await api('Sam')
    const samId = (await samApi.get<{ id: string }>('/auth/me')).id
    const forgetPhones = () => { db.sql(`DELETE FROM push_subscriptions WHERE user_id = ${sql(samId)}`) }
    forgetPhones()
    // Asked with no phone set up: the push looks for one, and finds none.
    nightId = (await (await api('Craig')).post<{ id: string }>('/movie-night', { filters: { decadeFrom: 1910, decadeTo: 1919 }, userIds: [samId] })).id
    const path = `/movie-night/${nightId}`
    const sam = (await signedIn('Sam')).page
    await sam.setViewportSize(MOBILE)
    const home = async () => {
      const asked = sam.waitForResponse((answer) => answer.url().endsWith('/attention/mine'))
      await sam.goto('/')
      await asked
    }
    const notice = sam.getByRole('link', { name: /not getting notifications|not reaching a phone/ })

    try {
      await home()
      await expect(notice).toContainText('This phone is not getting notifications')
      await sam.goto(path)
      await pick(sam, QUARRY)
      await sam.getByRole('button', { name: 'I’m done 1 picked' }).click()
      await expect(sam.getByText('You picked 1. Your phone isn’t getting notifications, so look back here for a match.')).toBeVisible()
      await expect(sam.getByRole('link', { name: 'Turn them on' })).toHaveAttribute('href', '/settings?tab=notifications')

      // What "Turn on" does, which a test browser cannot: it has no push service of its own.
      await registerDevice(samApi, 'al4-sam')
      await sam.reload()
      await expect(sam.getByText('You picked 1. You’ll be told the moment there’s a match.')).toBeVisible()
      await expect(sam.getByRole('link', { name: 'Turn them on' })).toHaveCount(0)
      await home()
      await expect(sam.getByRole('heading', { name: 'The collection' })).toBeVisible()
      await expect(notice).toHaveCount(0)

      // In Sam's quiet hours the phone would stay silent until the evening had gone.
      const clock = (hours: number) => new Intl.DateTimeFormat('en-GB', { timeZone: 'Europe/London', hour: '2-digit', minute: '2-digit' }).format(Date.now() + hours * 3_600_000)
      await samApi.put('/notifications/preferences', { quietHoursStart: clock(-1), quietHoursEnd: clock(1) })
      await sam.goto(path)
      await expect(sam.getByText('You picked 1. It’s your quiet hours, so look back here for a match.')).toBeVisible()
      expect(await frame(sam)).toEqual(STILL)
      await sam.screenshot({ path: testInfo.outputPath('al4-quiet-390.png') })
    } finally {
      await samApi.put('/notifications/preferences', { clearQuietHours: true })
      forgetPhones()
    }
  })
})
