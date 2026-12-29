import { EventEmitter } from 'node:events'

import type { Page } from '@playwright/test'

import { settleBeforeLeaving } from '../support/settle.ts'
import { expect, test } from '../support/test.ts'

// DECISIONS.md #367. WebKit cancels everything a page has in flight the moment a navigation
// starts, so the harness lets a page settle before any navigation a case asks for. Made certain
// here, not left to timing: the save is held at the network until the reload has been asked for.
// A reload that did not wait would go first, and in WebKit it would cancel the save outright.
test('a reload asked for while a save is still out waits for its answer, so the save lands', async ({ signedIn, api }) => {
  const mark = await api('Mark')
  const before = await mark.get<{ digestMode: boolean }>('/notifications/preferences')
  const { page } = await signedIn('Mark')
  try {
    await page.goto('/settings/notifications')
    const digest = page.getByRole('switch', { name: 'Daily digest', exact: true })
    await expect(digest).toHaveAttribute('aria-checked', String(before.digestMode))

    const order: string[] = []
    page.on('response', (response) => {
      if (response.request().method() === 'PUT' && response.url().endsWith('/api/v1/notifications/preferences')) {
        order.push(`save answered ${response.status()}`)
      }
    })
    page.on('request', (request) => {
      if (request.isNavigationRequest() && request.frame() === page.mainFrame()) order.push('reload')
    })
    let release!: () => void
    const held = new Promise<void>((resolve) => (release = resolve))
    let sent!: () => void
    const out = new Promise<void>((resolve) => (sent = resolve))
    await page.route('**/api/v1/notifications/preferences', async (route) => {
      if (route.request().method() !== 'PUT') return route.continue()
      sent()
      await held
      return route.continue()
    })

    await digest.click()
    await out
    const reloading = page.reload()
    release()
    await reloading

    expect(order).toEqual(['save answered 200', 'reload'])
    await expect(page.getByRole('switch', { name: 'Daily digest', exact: true })).toHaveAttribute('aria-checked', String(!before.digestMode))
  } finally {
    await mark.put('/notifications/preferences', { digestMode: before.digestMode })
  }
})

/** A page that says only what a case makes it say, to hold a browser's rare silence still. */
class SilentPage extends EventEmitter {
  readonly went: string[] = []
  private readonly main = {}

  goto = (address: string): Promise<null> => {
    this.went.push(address)
    return Promise.resolve(null)
  }

  reload = (): Promise<null> => Promise.resolve(null)

  asksFor(url: string, resourceType = 'document') {
    const request = {
      url: () => url,
      method: () => 'GET',
      resourceType: () => resourceType,
      isNavigationRequest: () => resourceType === 'document',
      frame: () => this.main,
    }
    this.emit('request', request)
    return {
      answered: () => this.emit('response', { request: () => request, fromServiceWorker: () => false }),
      finished: () => this.emit('requestfinished', request),
    }
  }
}

// #471. eBay's stand-in page sends the person on before it has finished loading, and on 29 Dec
// Chromium never said how its request ended. The browser had left it long before.
test('a page already left holds nothing up when the browser never says it finished', async () => {
  const page = new SilentPage()
  settleBeforeLeaving(page as unknown as Page)
  page.asksFor('https://auth.ebay.com/oauth2/authorize').answered()
  const back = page.asksFor('http://localhost/settings/ebay/connected')
  back.answered()
  back.finished()

  await page.goto('/settings?tab=ebay')

  expect(page.went).toEqual(['/settings?tab=ebay'])
})

test('the page being left still waits for its own document and for what that asked for', async () => {
  const page = new SilentPage()
  settleBeforeLeaving(page as unknown as Page)
  page.asksFor('https://auth.ebay.com/oauth2/authorize').answered()
  const back = page.asksFor('http://localhost/settings/ebay/connected')
  back.answered()
  const chunk = page.asksFor('http://localhost/assets/settings.js', 'script')
  const leaving = page.goto('/settings?tab=ebay')

  // Longer than the quiet half second, with one of the two still out each time.
  await new Promise((resolve) => setTimeout(resolve, 700))
  expect(page.went).toEqual([])
  back.finished()
  await new Promise((resolve) => setTimeout(resolve, 700))
  expect(page.went).toEqual([])
  chunk.finished()
  await leaving

  expect(page.went).toEqual(['/settings?tab=ebay'])
})
