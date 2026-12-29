import type { Page } from '@playwright/test'

import { posters } from '../support/cinema-view.ts'
import { ADMIN, PHONE, phoneShots } from '../support/phone.ts'
import { tapKeepingPlace, wheelTo } from '../support/scroll-place.ts'
import { expect, test } from '../support/test.ts'

// #469: Deals showed its first 60 and no way to the rest (60 of 287 on 27 Dec, 60 of 151 inside
// one shop's filter). Here one shop has 130, so its filter alone needs "Show more" twice. Each
// is matched to a film, so any card can be opened and come back from.

const SHOP = 'Fenwick Discs'
const FILM = 'Copper Canyon'
const title = (n: number) => `Fenwick find ${String(n).padStart(3, '0')}`

test('Deals reaches every deal, 60 at a time, and keeps your place', async ({ db, signedIn }, testInfo) => {
  db.sql(`INSERT INTO deals (id, retailer_name_snapshot, movie_id, title_snapshot, url, format_code, price)
    SELECT gen_random_uuid(), '${SHOP}', (SELECT id FROM movies WHERE title = '${FILM}' AND deleted_at IS NULL LIMIT 1),
      'Fenwick find ' || lpad(n::text, 3, '0'), 'https://fenwick.example/' || n, 'blu_ray', 5 + n / 100.0
    FROM generate_series(0, 129) AS n`)
  try {
    const { page } = await signedIn(ADMIN)
    await posters(page)
    await page.setViewportSize(PHONE)
    await page.goto('/deals')
    await page.getByRole('button', { name: SHOP, exact: true }).click()

    const main = page.locator('#main-content')
    const cards = page.getByRole('article')
    const more = page.getByRole('button', { name: 'Show more', exact: true })
    const count = (words: string) => page.getByText(`${words} matching your filters.`, { exact: true })
    const place = () => main.evaluate((panel) => panel.scrollTop)
    const keeps = (at: number) => expect.poll(async () => Math.abs((await place()) - at)).toBeLessThanOrEqual(2)

    await expect(count('60 of 130 deals')).toBeVisible()
    await expect(cards).toHaveCount(60)

    // The next 60 open under the reader: the page stays where it is, and the first of them is
    // where the button was.
    const asked = await tapKeepingPlace(main, more)
    await expect(count('120 of 130 deals')).toBeAttached()
    await expect(cards).toHaveCount(120)
    await expect(cards.nth(60)).toBeInViewport()
    await expect(cards.nth(60)).toBeFocused()
    await keeps(asked)
    await page.screenshot({ path: testInfo.outputPath('deals-more-opened-390.png') })

    // A film opened from among them, before scrolling again, comes back to the same place.
    const left = await tapKeepingPlace(main, page.getByRole('link', { name: title(60), exact: true }))
    await expect(page.getByRole('heading', { level: 1, name: FILM })).toBeVisible()
    await page.goBack()
    await expect(cards).toHaveCount(120)
    await expect(page.getByRole('link', { name: title(60), exact: true })).toBeInViewport()
    await keeps(left)

    // Dismissing one further down takes that one out, brings the next in, and moves nothing.
    const unwanted = cards.filter({ hasText: title(75) })
    await wheelTo(main, unwanted, 250)
    const at = await tapKeepingPlace(main, unwanted.getByRole('button', { name: 'Not interested' }))
    await expect(count('120 of 129 deals')).toBeAttached()
    await expect(unwanted).toHaveCount(0)
    await expect(cards).toHaveCount(120)
    await keeps(at)

    // The last few, and the button goes: every deal once, in order, and none skipped.
    await more.click()
    await expect(count('129 deals')).toBeAttached()
    await expect(more).toHaveCount(0)
    expect(await cards.getByRole('heading').allTextContents())
      .toEqual(Array.from({ length: 130 }, (_, n) => title(n)).filter((name) => name !== title(75)))

    // A changed filter starts again at its first 60.
    await page.getByRole('button', { name: 'Blu-ray', exact: true }).click()
    await expect(count('60 of 129 deals')).toBeVisible()
    await expect(cards).toHaveCount(60)

    // The close-out pictures (batch-verify.md): the button under the last card, and the count
    // line once it has been used.
    const shop = `/deals?shop=${SHOP.replace(' ', '+')}`
    const ready = (words: string, toButton: boolean) => async (shown: Page) => {
      await expect(shown.getByText(`${words} matching your filters.`, { exact: true })).toBeVisible()
      if (toButton) await shown.getByRole('button', { name: 'Show more', exact: true }).scrollIntoViewIfNeeded()
    }
    const files = [
      ...await phoneShots(signedIn, ADMIN, 'deals-more-button', shop, { prepare: posters, ready: ready('60 of 129 deals', true) }, testInfo),
      ...await phoneShots(signedIn, ADMIN, 'deals-more-count', `${shop}&shown=120`, { prepare: posters, ready: ready('120 of 129 deals', false) }, testInfo),
    ]
    expect(files).toHaveLength(4)

    // Dismissing one half off the top of the screen: the browser may hold the deals below it still
    // instead, by scrolling back the one row that went. Either way nothing in view jumps (#471).
    const edge = cards.filter({ hasText: title(20) })
    await wheelTo(main, edge, -60)
    const row = (await cards.nth(1).boundingBox())!.y - (await cards.nth(0).boundingBox())!.y
    const cut = await tapKeepingPlace(main, edge.getByRole('button', { name: 'Not interested' }))
    await expect(count('60 of 128 deals')).toBeAttached()
    await expect(edge).toHaveCount(0)
    await expect.poll(async () => {
      const moved = (await place()) - cut
      return Math.min(Math.abs(moved), Math.abs(moved + row))
    }).toBeLessThanOrEqual(2)
  } finally {
    db.sql(`DELETE FROM deals WHERE retailer_name_snapshot = '${SHOP}'`)
  }
})
