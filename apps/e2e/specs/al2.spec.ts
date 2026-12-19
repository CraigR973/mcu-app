import { randomUUID } from 'node:crypto'
import type { Page } from '@playwright/test'
import { expect, test } from '../support/test.ts'

const sql = (value: unknown) => `'${String(value).replaceAll("'", "''")}'`

// Ten films of the spec's own, and the only ones from the 1920s: what the night below deals. Some
// titles run to three lines on a phone, which is where they used to be cut short.
const FILMS = [
  'The Remarkable and Entirely True Account of the Harbourmaster’s Daughter',
  'Saltmarsh',
  'A Short History of the Lamplighters of Kestrel Street',
  'Tin Whistle',
  'The Night Ferry Leaves Without Us',
  'Gaslight Parade',
  'The Curious Voyage of the Good Ship Marigold and Her Crew of Nine',
  'Hollow Moon',
  'An Orchard in the Rain',
  'Seven Clocks',
].map((title) => ({ id: randomUUID(), title }))

/** The list as a person holding the phone has it: what is whole, and what is cut. */
const onScreen = (page: Page) =>
  page.evaluate(() => {
    const list = document.querySelector('ul[aria-label="Films to pick from"]') as HTMLElement
    const top = (document.querySelector('main') as HTMLElement).getBoundingClientRect().top
    const dock = Array.from(document.querySelectorAll('button')).find((b) => b.textContent?.trim() === 'Add a film')?.parentElement
    const bottom = dock ? dock.getBoundingClientRect().top : innerHeight
    const rows = Array.from(list.children).map((row) => row.getBoundingClientRect())
    const cut = Array.from(list.querySelectorAll<HTMLElement>('*')).filter((el) => {
      const style = getComputedStyle(el)
      if (el.classList.contains('sr-only') || style.overflow === 'visible') return false
      return el.scrollWidth > el.clientWidth + 1 || el.scrollHeight > el.clientHeight + 1
    })
    return {
      whole: rows.filter((row) => row.top >= top && row.bottom <= bottom + 0.5).length,
      cut: cut.map((el) => el.textContent),
      sideways: document.documentElement.scrollWidth - innerWidth,
    }
  })

// AL2 (#422): the night opens on its films, and an idea is the top of everyone's list, its owner's
// pick, and able to make the match. Measured on the phone the criteria name, 390 × 844.
test('AL2 a night opens on its films, and a film put forward tops everyone’s list and can make the match', async ({ signedIn, api, db }, testInfo) => {
  db.sql(FILMS.map((film, n) => `INSERT INTO movies (id,title,original_title,year,media_type,runtime_minutes,genres) VALUES (${sql(film.id)},${sql(film.title)},${sql(film.title)},${String(1920 + n)},'film',${String(80 + n)},'[{"id":18,"name":"Drama"}]'::jsonb);
    INSERT INTO collection_items (id,movie_id,formats,location,condition) VALUES (${sql(randomUUID())},${sql(film.id)},'["blu_ray"]'::jsonb,'Lounge','good');`).join('\n'))
  let nightId: string | null = null
  try {
    const craigApi = await api('Craig')
    const markApi = await api('Mark')
    const markId = (await markApi.get<{ id: string }>('/auth/me')).id
    nightId = (await craigApi.post<{ id: string }>('/movie-night', { filters: { decadeFrom: 1920, decadeTo: 1929 }, userIds: [markId] })).id
    const path = `/movie-night/${nightId}`

    // Films first: who is in, one line of what to do, then the list.
    const craig = (await signedIn('Craig')).page
    await craig.setViewportSize({ width: 390, height: 844 })
    await craig.goto(path)
    const list = craig.getByRole('list', { name: 'Films to pick from' })
    await expect(list.getByRole('listitem')).toHaveCount(10)
    await expect(craig.getByRole('heading', { level: 1 })).toHaveText('Tonight with Mark')
    await expect(craig.getByText('Ten from the shelf. Pick every one you’d happily watch. Picks stay private until you match.')).toBeVisible()
    const opened = await onScreen(craig)
    expect(opened.whole).toBeGreaterThanOrEqual(4)
    expect(opened.cut).toEqual([])
    expect(opened.sideways).toBeLessThanOrEqual(0)
    for (const film of FILMS) await expect(list.getByRole('button', { name: `Pick ${film.title}`, exact: true })).toHaveCount(1)
    await craig.screenshot({ path: testInfo.outputPath('al2-opened-390.png') })

    // Mark's idea, from the one way to add a film: a film that is nobody's and not on the shelf.
    const mark = (await signedIn('Mark')).page
    await mark.setViewportSize({ width: 390, height: 844 })
    await mark.goto(path)
    await mark.getByRole('button', { name: 'Add a film' }).click()
    const sheet = mark.getByRole('dialog', { name: 'Add a film' })
    await sheet.getByRole('combobox', { name: 'Search for a film to add' }).fill('Tidewater Almanac')
    await sheet.getByRole('option', { name: /Tidewater Almanac/ }).first().click()
    await expect(sheet).toBeHidden()
    const marksTop = mark.getByRole('list', { name: 'Films to pick from' }).getByRole('listitem').first()
    await expect(marksTop).toContainText('Your idea')
    await expect(marksTop.getByRole('button', { name: 'Picked Tidewater Almanac' })).toHaveAttribute('aria-pressed', 'true')
    await expect(mark.getByRole('list', { name: 'Who’s in' }).getByRole('listitem').first()).toContainText('1 picked')
    await mark.screenshot({ path: testInfo.outputPath('al2-idea-mark-390.png') })

    // It is at the top for Craig too, and marked as Mark's. That Mark has picked it is not said.
    await craig.goto(path)
    const craigsTop = list.getByRole('listitem').first()
    await expect(craigsTop).toContainText('Mark’s idea')
    await expect(craigsTop.getByRole('button', { name: 'Pick Tidewater Almanac' })).toHaveAttribute('aria-pressed', 'false')
    expect((await onScreen(craig)).whole).toBeGreaterThanOrEqual(4)

    // So one tap from Craig is the match, and it is the first thing on the page, whole.
    await craigsTop.getByRole('button', { name: 'Pick Tidewater Almanac' }).click()
    const matchIsFirst = async (page: Page) => {
      const card = page.getByRole('status').filter({ hasText: "It's a match" })
      await expect(card).toBeVisible()
      await expect(card).toContainText('Tidewater Almanac')
      const box = (await card.boundingBox())!
      const room = await page.evaluate(() => {
        const main = (document.querySelector('main') as HTMLElement).getBoundingClientRect()
        const tabs = document.querySelector('nav[aria-label="Primary mobile navigation"]')?.getBoundingClientRect()
        return { top: main.top, bottom: tabs?.top ?? innerHeight }
      })
      expect(box.y - room.top).toBeGreaterThanOrEqual(0)
      expect(box.y - room.top).toBeLessThanOrEqual(32)
      expect(box.y + box.height).toBeLessThanOrEqual(room.bottom)
    }
    await matchIsFirst(craig)
    // However the page is opened: from the link, long after.
    await mark.goto(path)
    await matchIsFirst(mark)
    await mark.screenshot({ path: testInfo.outputPath('al2-match-390.png') })
  } finally {
    // The night, then the films for good: a plain DELETE only moves a copy to the Trash.
    const ids = FILMS.map((film) => sql(film.id)).join(',')
    db.sql(`BEGIN; SET LOCAL app.permanent_delete = 'on';
      ${nightId ? `DELETE FROM movie_night_sessions WHERE id = ${sql(nightId)};` : ''}
      DELETE FROM movie_night_suggestions WHERE movie_id IN (${ids});
      DELETE FROM collection_items WHERE movie_id IN (${ids});
      DELETE FROM movies WHERE id IN (${ids}); COMMIT`)
    expect(db.scalar(`SELECT count(*) FROM movies WHERE id IN (${ids})`)).toBe('0')
  }
})
