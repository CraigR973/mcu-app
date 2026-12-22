import { randomUUID } from 'node:crypto'
import type { BrowserContext, Page } from '@playwright/test'
import { test as base, expect } from '../support/test.ts'

const sql = (value: unknown) => `'${String(value).replaceAll("'", "''")}'`

/** Two films of the spec's own, on the shelf and in nobody's diary. */
const FILMS = [
  { id: randomUUID(), title: 'AO1 Lighthouse' },
  { id: randomUUID(), title: 'AO1 Harbour' },
] as const
const FILM_IDS = FILMS.map(film => sql(film.id)).join(',')

type Fixture = { night: string; day: string }

// AO1 (#434): a night two days ago at 20:00 in London, Craig's, with Mark: both picked both films
// and nobody settled, so it is still open, and due to close. Asked of both whatever the hour now,
// since six the morning after has gone. Written straight into the harness's disposable Postgres
// (nobody can pick on a night that has gone); every screen reads it through the real API. Its
// filters keep the shelf it offers small, as the other nights' cases do.
const test = base.extend<{ unsettled: Fixture }>({
  unsettled: async ({ db }, use) => {
    const parts = new Intl.DateTimeFormat('en-GB', { timeZone: 'Europe/London', year: 'numeric', month: '2-digit', day: '2-digit' }).formatToParts()
    const part = (type: Intl.DateTimeFormatPartTypes) => parts.find(item => item.type === type)?.value
    const today = `${part('year')}-${part('month')}-${part('day')}`
    const day = new Date(Date.parse(`${today}T12:00:00Z`) - 2 * 86400000).toISOString().slice(0, 10)
    const craigId = db.scalar("SELECT id FROM profiles WHERE display_name='Craig'")
    const markId = db.scalar("SELECT id FROM profiles WHERE display_name='Mark'")
    const night = randomUUID()
    const cards = FILMS.map(() => randomUUID())
    // 20:00 in London, in UTC: an hour earlier in summer.
    const at = db.scalar(`SELECT to_char(timezone('UTC', timezone('Europe/London', ${sql(`${day} 20:00`)}::timestamp)), 'YYYY-MM-DD HH24:MI')`)
    db.sql(`INSERT INTO movie_night_sessions (id,created_by,invite_token,filters,created_at) VALUES (${sql(night)},${sql(craigId)},${sql(randomUUID())},'{"decadeFrom": 1900, "decadeTo": 1909}'::jsonb,${sql(at)});
      INSERT INTO movie_night_participants (id,session_id,user_id,joined_at_utc,last_seen_utc) VALUES
        (${sql(randomUUID())},${sql(night)},${sql(craigId)},${sql(at)},${sql(at)}),
        (${sql(randomUUID())},${sql(night)},${sql(markId)},${sql(at)},${sql(at)});
      ${FILMS.map((film, n) => `INSERT INTO movies (id,title,original_title,year,media_type,runtime_minutes,genres)
          VALUES (${sql(film.id)},${sql(film.title)},${sql(film.title)},1905,'film',90,'[{"id":18,"name":"Drama"}]'::jsonb);
        INSERT INTO collection_items (id,movie_id,formats,location,condition) VALUES (${sql(randomUUID())},${sql(film.id)},'["blu_ray"]'::jsonb,'Lounge','good');
        INSERT INTO movie_night_suggestions (id,session_id,movie_id,title,year,created_at_utc)
          VALUES (${sql(cards[n])},${sql(night)},${sql(film.id)},${sql(film.title)},1905,${sql(at)});`).join('\n')}
      ${[craigId, markId].flatMap(person => cards.map(card => `INSERT INTO movie_night_votes (id,session_id,user_id,suggestion_id,liked,created_at_utc)
        VALUES (${sql(randomUUID())},${sql(night)},${sql(person)},${sql(card)},true,${sql(at)});`)).join('\n')}`)
    try {
      await use({ night, day })
    } finally {
      // The night, then the films for good: a plain DELETE only moves a copy to the Trash.
      db.sql(`BEGIN; SET LOCAL app.permanent_delete = 'on';
        DELETE FROM movie_night_sessions WHERE id=${sql(night)};
        DELETE FROM movie_night_suggestions WHERE movie_id IN (${FILM_IDS});
        DELETE FROM watch_log WHERE movie_id IN (${FILM_IDS});
        DELETE FROM collection_items WHERE movie_id IN (${FILM_IDS});
        DELETE FROM movies WHERE id IN (${FILM_IDS}); COMMIT`)
      expect(db.scalar(`SELECT count(*) FROM movies WHERE id IN (${FILM_IDS})`)).toBe('0')
    }
  },
})

type SignedIn = (person: 'Craig' | 'Mark') => Promise<{ context: BrowserContext; page: Page }>

/** A phone at 390 × 844. TMDB's posters are answered here, never fetched. */
async function phone(signedIn: SignedIn, person: 'Craig' | 'Mark'): Promise<{ context: BrowserContext; page: Page }> {
  const session = await signedIn(person)
  await session.page.setViewportSize({ width: 390, height: 844 })
  await session.context.route('https://image.tmdb.org/t/p/**', route => route.fulfill({
    contentType: 'image/svg+xml', body: '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 200 300"><rect width="200" height="300" fill="#345"/></svg>',
  }))
  return session
}

const noSidewaysScroll = (page: Page) => page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)

test('a night nobody settled: Home asks which film, Craig says it for both, then takes it back — 390 × 844', async ({ signedIn, db, unsettled }, testInfo) => {
  const shot = async (page: Page, name: string) => {
    expect(await noSidewaysScroll(page)).toBe(true)
    await page.screenshot({ path: testInfo.outputPath(`ao1-${name}-390.png`), fullPage: true })
  }
  const diaries = () => db.scalar(`SELECT coalesce(string_agg(p.display_name || ' ' || m.title || ' ' || w.watched_at::text, ', ' ORDER BY p.display_name, m.title), '')
    FROM watch_log w JOIN movies m ON m.id = w.movie_id JOIN profiles p ON p.id = w.user_id
    WHERE m.id IN (${FILM_IDS}) AND w.deleted_at IS NULL`)
  const settled = () => db.scalar(`SELECT coalesce(s.title, 'nothing') FROM movie_night_sessions n
    LEFT JOIN movie_night_suggestions s ON s.id = n.settled_suggestion_id WHERE n.id = ${sql(unsettled.night)}`)

  // Craig, on Home: the night is no longer in progress, and it asks which film it was.
  const craig = await phone(signedIn, 'Craig')
  await craig.page.goto('/')
  const needsYou = craig.page.getByRole('region', { name: /Needs you/ })
  const row = needsYou.getByRole('listitem').filter({ hasText: /^Did you watch one of these on / })
  await expect(row).toBeVisible()
  await expect(row).toContainText('With Mark')
  await expect(craig.page.getByText('Movie night in progress')).toHaveCount(0)
  await shot(craig.page, 'craig-home-which')

  // A film, then the night's usual answers; nothing is saved until then.
  await row.getByRole('button', { name: 'AO1 Harbour' }).click()
  await expect(row.getByText('You watched AO1 Harbour')).toBeVisible()
  expect(settled()).toBe('nothing')
  await shot(craig.page, 'craig-home-chosen')
  await row.getByRole('button', { name: 'Yes, log it for us both' }).click()
  await expect(needsYou.getByText('Logged for you and Mark')).toBeFocused()
  expect(diaries()).toBe(`Craig AO1 Harbour ${unsettled.day}, Mark AO1 Harbour ${unsettled.day}`)
  expect(settled()).toBe('AO1 Harbour')

  // Mark sees the night by the film it was, and is not asked.
  const mark = await phone(signedIn, 'Mark')
  await mark.page.goto(`/movie-night/${unsettled.night}`)
  await expect(mark.page.getByRole('heading', { level: 2, name: 'AO1 Harbour' })).toBeVisible()
  await expect(mark.page.getByText('Logged for you and Craig')).toBeVisible()
  await shot(mark.page, 'mark-night-page')
  await mark.page.goto('/')
  await expect(mark.page.getByRole('region', { name: 'Featured film' }).or(mark.page.getByRole('group', { name: 'Feeling lucky' })).first()).toBeVisible()
  await expect(mark.page.getByText(/^Did you watch /)).toHaveCount(0)

  // Undo takes back the answer and the film with it, and the question is as it was.
  await needsYou.getByRole('button', { name: 'Undo' }).click()
  // Both films are offered again, the focus on the first of them (they were picked together).
  await expect(row.getByRole('button', { name: 'AO1 Lighthouse' })).toBeVisible()
  await expect(row.getByRole('button', { name: 'AO1 Harbour' })).toBeVisible()
  expect(await craig.page.evaluate(() => document.activeElement?.textContent)).toMatch(/^AO1 (Lighthouse|Harbour)$/)
  expect(diaries()).toBe('')
  expect(settled()).toBe('nothing')
  await shot(craig.page, 'craig-home-undone')
})
