import { randomUUID } from 'node:crypto'
import type { Locator, Page } from '@playwright/test'

import { expect, test } from '../support/test.ts'

// AI4 (#406): Add a disc rebuilt from the owner's approved mock-up. One screen at a phone's size
// once the film is picked, nothing below the sections moves when one is chosen, and after Add
// the page stays for the next disc with its format and place kept.

/** Printed on Quayside Semaphore in the fake eBay; no other case scans it. */
const BARCODE = '5051429700205'

interface Copy {
  id: string
  formats: string[]
  section: string | null
  shelf: string | null
}

/** Where the element starts on the page, whatever the scroll. */
function top(part: Locator): Promise<number> {
  return part.evaluate((element) => element.getBoundingClientRect().top + window.scrollY)
}

/** On the screen as it stands, and not under the Add bar or the tab bar: the middle of it and
 *  its bottom edge are both itself. */
async function onScreen(part: Locator) {
  await expect(part).toBeInViewport({ ratio: 1 })
  const drawn = await part.evaluate((element) => {
    const box = element.getBoundingClientRect()
    const x = box.left + box.width / 2
    return [box.top + box.height / 2, box.bottom - 2].map((y) => {
      const hit = document.elementFromPoint(x, y)
      return hit !== null && (hit === element || element.contains(hit))
    })
  })
  expect(drawn).toEqual([true, true])
}

async function fitsThePhone(page: Page) {
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true)
}

for (const theme of ['light', 'dark']) {
  test(`AI4 at 375 × 812 in ${theme}: once a film is picked, its format, place and Add fit one screen, and choosing a section moves nothing`, async ({ signedIn }, testInfo) => {
    const { page, context } = await signedIn('Craig')
    await context.addInitScript((value) => localStorage.setItem('mcu-theme', value), theme)
    await page.setViewportSize({ width: 375, height: 812 })
    await page.goto('/collection/add')
    await page.getByRole('searchbox', { name: 'Search by title' }).fill('Quayside Semaphore')
    await page.getByRole('button', { name: 'Search', exact: true }).click()
    await page.getByRole('list', { name: 'Films found' }).getByRole('button', { name: /Quayside Semaphore/ }).click()

    // Picked, with no scrolling by anyone: the film, the formats, the sections, the row beneath
    // them and the Add button are all on the screen, and the rest is folded away.
    const more = page.getByRole('button', { name: /More details/ })
    await expect(more).toHaveAttribute('aria-expanded', 'false')
    const sections = page.getByRole('group', { name: 'Section' })
    for (const part of [
      page.getByRole('region', { name: 'The film' }),
      page.getByRole('group', { name: 'Formats' }),
      sections,
      page.getByRole('textbox', { name: 'Location' }),
      page.getByRole('button', { name: 'Add this disc', exact: true }),
    ]) {
      await onScreen(part)
    }
    await fitsThePhone(page)
    await page.screenshot({ path: testInfo.outputPath(`ai4-picked-${theme}-375.png`) })

    // No jumps: ticking a format leaves the sections where they were, and the row holds its
    // place whether it is a box or a section's shelves.
    const sectionsAt = await top(sections)
    await page.getByRole('button', { name: 'Blu-ray', exact: true }).click()
    await expect(page.getByText('Pick two discs only when one box holds both', { exact: false })).toBeVisible()
    expect(await top(sections)).toBe(sectionsAt)
    const before = await top(more)
    await sections.getByRole('button', { name: 'Front', exact: true }).click()
    const shelves = page.getByRole('group', { name: 'Shelf' })
    await expect(shelves).toBeVisible()
    expect(await top(more)).toBe(before)
    await shelves.getByRole('button', { name: '2nd shelf' }).click()
    expect(await top(more)).toBe(before)
    await onScreen(shelves)
    await onScreen(page.getByRole('button', { name: 'Add to Front · 2nd shelf', exact: true }))
    expect(await top(sections)).toBe(sectionsAt)
    await fitsThePhone(page)
    await page.screenshot({ path: testInfo.outputPath(`ai4-shelf-${theme}-375.png`) })
  })
}

test('AI4 a scanned disc goes in and the page stays, so the next disc starts with its format and place', async ({ signedIn, api, db }) => {
  const craig = await api('Craig')
  const { page } = await signedIn('Craig')
  // What each add sent, and the copy it made.
  const made: { barcode: unknown; copy: Copy }[] = []
  page.on('response', async (response) => {
    if (response.url().endsWith('/api/v1/collection') && response.request().method() === 'POST' && response.ok()) {
      const sent = response.request().postDataJSON() as Record<string, unknown>
      made.push({ barcode: sent.barcode ?? null, copy: (await response.json()) as Copy })
    }
  })
  try {
    await page.goto('/collection/add')
    await expect(page.getByRole('heading', { name: 'Which film?' })).toBeVisible()
    await page.getByRole('button', { name: 'Type the barcode digits instead' }).click()
    await page.getByLabel('Barcode digits').fill(BARCODE)
    await page.getByRole('button', { name: 'Look up' }).click()
    await expect(page.getByText('Is this the disc?')).toBeVisible()
    await page.getByRole('button', { name: 'Yes, this is it' }).click()

    // The fake shop's three listings all say Blu-ray, so the format comes ticked, and says why.
    await expect(page.getByRole('region', { name: 'The film' })).toContainText('barcode saved')
    await expect(page.getByRole('button', { name: 'Blu-ray', exact: true })).toHaveAttribute('aria-pressed', 'true')
    await expect(page.getByText('Ticked from the shop listings. Tick two only for a combo pack.')).toBeVisible()
    await page.getByRole('group', { name: 'Section' }).getByRole('button', { name: 'Front', exact: true }).click()
    await page.getByRole('group', { name: 'Shelf' }).getByRole('button', { name: '2nd shelf' }).click()
    await expect(page.getByText('Kept for the next disc too.')).toBeVisible()
    await page.getByRole('button', { name: 'Add to Front · 2nd shelf', exact: true }).click()

    // The page stays: what went in, the way to its film, and the next scan one tap away.
    const added = page.getByRole('status').filter({ hasText: 'Added Quayside Semaphore' })
    await expect(added).toContainText('Blu-ray · Front · 2nd shelf')
    await expect(added.getByRole('link', { name: 'Open film' })).toBeVisible()
    await expect(page.getByRole('heading', { name: 'Next disc?' })).toBeVisible()
    await expect(page.getByRole('button', { name: 'Scan the next disc' })).toBeVisible()
    await expect(page.getByText('Blu-ray, Front · 2nd shelf')).toBeVisible()

    // The next box, one TMDB does not have, starts as the last one was.
    const title = `AI4 next ${randomUUID().slice(0, 8)}`
    await page.getByRole('searchbox', { name: 'Search by title' }).fill(title)
    await page.getByRole('button', { name: 'Search', exact: true }).click()
    await page.getByRole('button', { name: `Add “${title}” by its title` }).click()
    await expect(page.getByRole('button', { name: 'Blu-ray', exact: true })).toHaveAttribute('aria-pressed', 'true')
    await expect(page.getByText('As your last disc. Tick two only for a combo pack.')).toBeVisible()
    await expect(page.getByRole('group', { name: 'Shelf' }).getByRole('button', { name: '2nd shelf' })).toHaveAttribute('aria-pressed', 'true')
    await expect(page.getByText('Same place as your last disc.')).toBeVisible()
    await page.getByRole('button', { name: 'Add to Front · 2nd shelf', exact: true }).click()
    await expect(page.getByText(`This visit: Quayside Semaphore, ${title}.`)).toBeVisible()

    await expect.poll(() => made.length).toBe(2)
    expect(made.map(({ barcode, copy }) => [copy.formats, copy.section, copy.shelf, barcode])).toEqual([
      [['blu_ray'], 'Front', '2nd', BARCODE],
      [['blu_ray'], 'Front', '2nd', null],
    ])
  } finally {
    for (const { copy } of made) await craig.delete(`/collection/${copy.id}`)
    // The confirmed scan is remembered by its barcode; the case leaves the shop to answer again.
    db.sql(`DELETE FROM barcode_lookups WHERE barcode = '${BARCODE}'`)
  }
})
