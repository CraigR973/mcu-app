import type { Page } from '@playwright/test'
import { posters } from '../support/cinema-view.ts'
import { ADMIN, KEEPER, PHONE, phoneShots } from '../support/phone.ts'
import { expect, test } from '../support/test.ts'
import { world } from '../support/world.ts'

// AS3 (MK61-01, UX62-01): Deals drew the grey placeholder for 264 of 287 live sale cards,
// though every one stored the shop's picture, and cut each title to one line. The sale here is
// seeded the way those cards were made: by the app's own sale check, reading a shop's sale
// page (the fake Zavvi's), for discs the catalogue does not hold.

const PICTURES = 'https://www.zavvi.com/images/as3/'
const BROKEN = `${PICTURES}gone.jpg`

const SALE = [
  { title: 'Harbour Lights (1961) Limited Edition Blu-ray with Booklet and Reversible Sleeve', price: '12.00', was: '24.99', image: `${PICTURES}harbour-lights.jpg` },
  { title: 'Night Shift Double Bill: Night Shift and The Late Watch 4K UHD Collector’s Edition', price: '20.00', was: '34.99', image: `${PICTURES}night-shift.jpg` },
  { title: 'Saltmarsh (1974) Blu-ray', price: '9.00', was: '17.99', image: `${PICTURES}saltmarsh.jpg` },
  { title: 'Quillfeather Road 4K UHD Steelbook', price: '17.50', was: '29.99', image: `${PICTURES}quillfeather-road.jpg` },
  { title: 'Ferryman’s Lantern (1983) Special Edition Blu-ray', price: '8.00', was: '19.99', image: `${PICTURES}ferrymans-lantern.jpg` },
  { title: 'Cold Meridian Blu-ray', price: '14.00', was: '21.99', image: BROKEN },
]

/** The shop's pictures, which the fake world has none of: a square box-art tile per disc,
 *  labelled, so a screenshot shows which picture is whose. One address answers 404. */
async function shopPictures(page: Page): Promise<void> {
  await page.route(`${PICTURES}**`, async (route) => {
    const url = route.request().url()
    if (url === BROKEN) return route.fulfill({ status: 404, body: '' })
    const name = new URL(url).pathname.split('/').pop()?.replace(/\.jpg$/, '') ?? ''
    const hue = [...name].reduce((sum, c) => sum + c.charCodeAt(0), 0) % 360
    await route.fulfill({
      contentType: 'image/svg+xml',
      body: `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 400 400"><rect width="400" height="400" fill="hsl(${hue} 55% 42%)"/><rect x="40" y="30" width="320" height="340" rx="10" fill="hsl(${(hue + 30) % 360} 45% 22%)"/><text x="200" y="190" fill="white" font-family="Georgia" font-size="30" text-anchor="middle">SHOP PICTURE</text><text x="200" y="235" fill="white" font-family="Georgia" font-size="24" text-anchor="middle">${name}</text></svg>`,
    })
  })
  await posters(page)
}

const cardsReady = async (page: Page) => {
  await expect(page.getByRole('heading', { level: 1, name: 'Deals' })).toBeVisible()
  await expect(page.locator('article').filter({ hasText: SALE[0].title }).first()).toBeVisible()
}

test('AS3 Deals draws each shop’s own picture and wraps its titles, at 390 × 844 in both themes', async ({ api, signedIn }, testInfo) => {
  world.setScenario({ sales: { 'www.zavvi.com': SALE } })
  const admin = await api(ADMIN)
  const run = await admin.post<{ written: number }>('/deals/scrape?dryRun=false')
  expect(run.written).toBeGreaterThanOrEqual(SALE.length)

  const deals = await admin.get<{ items: { title: string; imageUrl: string | null; movieId: string | null }[]; wantedEmpty: boolean }>('/deals')
  const seeded = deals.items.filter((deal) => SALE.some((card) => card.title === deal.title))
  expect(seeded.map((deal) => deal.imageUrl).sort()).toEqual(SALE.map((card) => card.image).sort())
  // The shape of 264 of the 287 live cards: a stored picture, no catalogued film.
  expect(seeded.filter((deal) => deal.movieId !== null).map((deal) => deal.title)).toEqual([])

  // What the keeper's phone shows, read off the page.
  const { page } = await signedIn(KEEPER)
  await page.setViewportSize(PHONE)
  await shopPictures(page)
  await page.goto('/deals')
  await cardsReady(page)
  for (const card of SALE) {
    const article = page.locator('article').filter({ hasText: card.title }).first()
    await article.scrollIntoViewIfNeeded()
    if (card.image === BROKEN) {
      // A picture that does not load is the placeholder, as before.
      await expect(article.getByAltText(`${card.title} poster`)).toHaveAttribute('src', '/placeholder-poster.svg')
      continue
    }
    const picture = article.getByAltText(`${card.title} picture`)
    await expect(picture).toHaveAttribute('src', card.image)
    await expect(picture).toHaveAttribute('referrerpolicy', 'no-referrer')
    await expect.poll(() => picture.evaluate((image: HTMLImageElement) => image.naturalWidth), { message: `${card.title}: drawn` }).toBeGreaterThan(0)
  }
  // The long titles wrap to a second line rather than losing the edition's words.
  const title = page.getByRole('heading', { level: 3, name: SALE[0].title })
  const lines = await title.evaluate((heading) => Math.round(heading.getBoundingClientRect().height / parseFloat(getComputedStyle(heading).lineHeight)))
  expect(lines).toBe(2)
  // While Wanted is empty, the page says what that means for eBay (MK61-06).
  const wanted = await admin.get<{ activeCount: number }>('/wanted?activeOnly=true')
  expect(deals.wantedEmpty).toBe(wanted.activeCount === 0)
  const line = page.getByText('Nothing is on Wanted, so only upgrades are searched on eBay.')
  if (deals.wantedEmpty) await expect(line).toBeVisible()
  else await expect(line).toHaveCount(0)

  // The close-out pictures (batch-verify.md): read before AS3 closes out.
  const files = await phoneShots(signedIn, KEEPER, 'deals', '/deals', { prepare: shopPictures, ready: cardsReady, more: 1 }, testInfo)
  expect(files).toHaveLength(4)
})
