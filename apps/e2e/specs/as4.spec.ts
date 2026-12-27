import type { Locator, Page } from '@playwright/test'
import { posters } from '../support/cinema-view.ts'
import { ADMIN, KEEPER, PHONE, phoneShots } from '../support/phone.ts'
import { expect, test } from '../support/test.ts'
import { world } from '../support/world.ts'

// AS4 (MK61-02, #452): every shop "was" on Deals got a struck price, a green badge and the
// sort. Arrow's is its RRP; of four live deals with a recorded history, two were at the shop's
// everyday price. Here the app's own sale check runs twice, as on two nights: what it saw on the
// first is what the second night's prices may be set against.

const PICTURES = 'https://www.arrowfilms.com/images/as4/'
const ARROW = 'www.arrowfilms.com'
const FILMS_101 = '101-films-store.com'

const RRP = { title: 'Lantern Bay (1968) Limited Edition Blu-ray', price: '18.00', was: '24.99', image: `${PICTURES}lantern-bay.jpg` }
const CLAIMED = { title: 'The Tin Orchard (1974) [Limited Edition] [Blu-ray]', price: '10.00', was: '22.00', image: `${PICTURES}tin-orchard.jpg` }
const DROPPED = { title: 'Marsh Signal (1981) (Standard Edition) (Blu-ray)', price: '12.00', was: '30.00', image: `${PICTURES}marsh-signal.jpg` }
const STANDING = { title: 'Winter Ferry (1959) [Special Edition] [Blu-ray]', price: '14.00', was: '19.99', image: `${PICTURES}winter-ferry.jpg` }

const sales = (dropped: string, claimed: typeof CLAIMED[]) => ({
  sales: {
    [ARROW]: { breadcrumb: '3 for £45 on selected Blu-rays', cards: [RRP] },
    [FILMS_101]: [{ ...DROPPED, price: dropped }, STANDING, ...claimed],
  },
})

/** The shops' pictures, which the fake world has none of. */
async function shopPictures(page: Page): Promise<void> {
  await page.route(`${PICTURES}**`, async (route) => {
    const name = new URL(route.request().url()).pathname.split('/').pop()?.replace(/\.jpg$/, '') ?? ''
    const hue = [...name].reduce((sum, c) => sum + c.charCodeAt(0), 0) % 360
    await route.fulfill({
      contentType: 'image/svg+xml',
      body: `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 400 400"><rect width="400" height="400" fill="hsl(${hue} 45% 24%)"/><text x="200" y="205" fill="white" font-family="Georgia" font-size="34" text-anchor="middle">${name}</text></svg>`,
    })
  })
  await posters(page)
}

const card = (page: Page, title: string): Locator => page.locator('article').filter({ hasText: title }).first()

const cardsReady = async (page: Page) => {
  await expect(page.getByRole('heading', { level: 1, name: 'Deals' })).toBeVisible()
  await expect(card(page, RRP.title)).toBeVisible()
}

test('AS4 Deals strikes and badges only a price the app has seen, at 390 × 844 in both themes', async ({ api, db, signedIn }, testInfo) => {
  const admin = await api(ADMIN)

  // The first night: one disc at £20, one at the £14 it still sells at.
  world.setScenario(sales('20.00', []))
  await admin.post('/deals/scrape?dryRun=false')
  // It was three nights ago, and the £14 has stood since 40 days ago.
  db.sql("UPDATE sale_prices SET seen_on = seen_on - 3, same_price_since = same_price_since - 3")
  db.sql("UPDATE sale_prices SET same_price_since = same_price_since - 37 WHERE address LIKE '%winter-ferry%'")
  // The page names the year only when it is not this one, so in January either may show it.
  const sawOn = db.scalar("SELECT to_char(seen_on, 'FMDD Mon') FROM sale_prices WHERE address LIKE '%marsh-signal%'")
  const since = db.scalar("SELECT to_char(same_price_since, 'FMDD Mon') FROM sale_prices WHERE address LIKE '%winter-ferry%'")

  // Tonight.
  world.setScenario(sales(DROPPED.price, [CLAIMED]))
  await admin.post('/deals/scrape?dryRun=false')

  const { page } = await signedIn(KEEPER)
  await page.setViewportSize(PHONE)
  await shopPictures(page)
  await page.goto('/deals')
  await cardsReady(page)

  // Arrow: an RRP is said as one, and its multibuy is named from the page's breadcrumb, not from
  // the menu's "2 for £10".
  const rrp = card(page, RRP.title)
  await expect(rrp).toContainText('RRP £24.99')
  await expect(rrp).toContainText('Multibuy: 3 for £45, £15.00 each.')

  // 101 Films, never seen dearer: the shop's word, and no more.
  const claimed = card(page, CLAIMED.title)
  await expect(claimed).toContainText('the shop says was £22.00')
  for (const unbacked of [rrp, claimed]) {
    await expect(unbacked.locator('s')).toHaveCount(0)
    await expect(unbacked).not.toContainText('%')
  }

  // Seen at £20 three nights ago: 40% off that, not the 60% off the £30 the shop claims.
  const dropped = card(page, DROPPED.title)
  await expect(dropped.locator('s')).toHaveText('£20.00')
  await expect(dropped).toContainText('−40%')
  await expect(dropped).toContainText(new RegExp(`The app saw it here at £20\\.00 on ${sawOn}( \\d{4})?\\.`))
  await expect(dropped).not.toContainText('30.00')

  // Forty days at £14: a standing price, whatever it is said to have been.
  const standing = card(page, STANDING.title)
  await expect(standing).toContainText('the shop says was £19.99')
  await expect(standing).toContainText(new RegExp(`At this price since ${since}( \\d{4})?\\.`))
  await expect(standing).not.toContainText('%')

  // The filter and the order go by what is backed: the shop's claims of 28% to 55% do not count.
  const backed = await admin.get<{ items: { title: string }[] }>('/deals?minDiscount=25')
  const titles = backed.items.map((deal) => deal.title)
  expect(titles).toContain(DROPPED.title)
  for (const unbacked of [RRP, CLAIMED, STANDING]) expect(titles).not.toContain(unbacked.title)
  const feed = await admin.get<{ items: { title: string }[] }>('/deals')
  const place = (title: string) => feed.items.findIndex((deal) => deal.title === title)
  expect(place(DROPPED.title)).toBeLessThan(Math.min(place(RRP.title), place(CLAIMED.title), place(STANDING.title)))

  // The close-out pictures (batch-verify.md): read before AS4 closes out. A shop at a time, by
  // the page's own filter, so each screen holds the labels this case is about.
  const only = (shop: string, title: string) => async (page: Page) => {
    await cardsReady(page)
    await page.getByRole('button', { name: shop, exact: true }).click()
    await expect(page.locator('article').filter({ hasNotText: shop })).toHaveCount(0)
    await expect(card(page, title)).toBeVisible()
  }
  const files = [
    ...await phoneShots(signedIn, KEEPER, 'deals-prices', '/deals', { prepare: shopPictures, ready: only('101 Films', DROPPED.title), more: 1 }, testInfo),
    ...await phoneShots(signedIn, KEEPER, 'deals-arrow', '/deals', { prepare: shopPictures, ready: only('Arrow Video', RRP.title) }, testInfo),
  ]
  expect(files).toHaveLength(6)
})
