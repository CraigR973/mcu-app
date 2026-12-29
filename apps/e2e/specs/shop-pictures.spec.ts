import { readFileSync } from 'node:fs'
import type { Page } from '@playwright/test'
import { ADMIN, KEEPER } from '../support/phone.ts'
import { expect, test } from '../support/test.ts'
import { world } from '../support/world.ts'

// The shops' pictures under the security header production sends. The harness's web server
// sends none, so AS3's case passed while the live header blocked every shop picture. Only the
// header's image rule is added here: the rest of it names production's own API.

const vercel = JSON.parse(readFileSync(new URL('../../../vercel.json', import.meta.url), 'utf8')) as {
  headers: { headers: { key: string; value: string }[] }[]
}
const IMAGE_RULE = vercel.headers
  .flatMap((entry) => entry.headers)
  .find((header) => header.key === 'Content-Security-Policy')
  ?.value.split(';')
  .map((directive) => directive.trim())
  .find((directive) => directive.startsWith('img-src '))

const ALLOWED = [
  { title: 'Tallow Creek (1958) Blu-ray', image: 'https://www.arrowfilms.com/images?url=tallow-creek.jpg' },
  { title: 'Pewter Orchard (1969) Blu-ray', image: 'https://101-films-store.com/cdn/shop/files/pewter-orchard.jpg' },
]
// A host the header does not name: it shows the header is being enforced at all.
const BLOCKED = { title: 'Lantern Marsh (1977) Blu-ray', image: 'https://pictures.example/lantern-marsh.jpg' }
const SALE = [...ALLOWED, BLOCKED].map((card) => ({ ...card, price: '11.00', was: '22.00' }))

async function shopPictures(page: Page): Promise<void> {
  for (const card of SALE) {
    await page.route(card.image, (route) =>
      route.fulfill({
        contentType: 'image/svg+xml',
        body: '<svg xmlns="http://www.w3.org/2000/svg" width="40" height="40"><rect width="40" height="40"/></svg>',
      }),
    )
  }
}

test('Deals draws Arrow’s and 101 Films’ pictures under production’s image rule', async ({ api, signedIn }) => {
  expect(IMAGE_RULE).toBeDefined()
  world.setScenario({ sales: { 'www.zavvi.com': SALE } })
  const admin = await api(ADMIN)
  await admin.post('/deals/scrape?dryRun=false')

  const { page } = await signedIn(KEEPER)
  await shopPictures(page)
  await page.goto('/')
  await expect(page.getByRole('heading', { level: 1 }).first()).toBeVisible()
  // The rule goes on the loaded page, then Deals opens without a reload: a document served by
  // Playwright in the server's place loses Chromium's leave to call the API on this machine.
  await page.evaluate((rule) => {
    const meta = document.createElement('meta')
    meta.httpEquiv = 'Content-Security-Policy'
    meta.content = rule
    document.head.append(meta)
    window.history.pushState({}, '', '/deals')
    window.dispatchEvent(new PopStateEvent('popstate'))
  }, IMAGE_RULE ?? '')

  for (const card of ALLOWED) {
    const picture = page.locator('article').filter({ hasText: card.title }).first().getByAltText(`${card.title} picture`)
    await picture.scrollIntoViewIfNeeded()
    await expect.poll(() => picture.evaluate((image: HTMLImageElement) => image.naturalWidth), { message: `${card.title}: drawn` }).toBeGreaterThan(0)
  }
  const refused = page.locator('article').filter({ hasText: BLOCKED.title }).first()
  await refused.scrollIntoViewIfNeeded()
  await expect(refused.getByAltText(`${BLOCKED.title} poster`)).toHaveAttribute('src', '/placeholder-poster.svg')
})
