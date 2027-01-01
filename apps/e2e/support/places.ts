import type { Page } from '@playwright/test'

/** Holds one read until it is let go. */
export async function hold(page: Page, path: string): Promise<() => void> {
  let release!: () => void
  const held = new Promise<void>((resolve) => { release = resolve })
  await page.route((url) => url.pathname === path, async (route) => { await held; await route.continue() })
  return release
}

type Kept = { __places: Record<string, number[]> }

/** Keeps every place each of these buttons (and folds) is drawn at, frame by frame, from the page's
 *  first. Call before the page opens; `placesDrawn` reads them (#481, #482). */
export async function watchPlaces(page: Page, names: string[]): Promise<void> {
  await page.addInitScript((wanted) => {
    const places: Record<string, number[]> = Object.fromEntries(wanted.map((name) => [name, []]))
    ;(window as unknown as Kept).__places = places
    const look = () => {
      for (const button of Array.from(document.querySelectorAll('main button, main summary'))) {
        const seen = places[button.textContent?.trim() ?? '']
        const top = Math.round(button.getBoundingClientRect().top)
        if (seen && seen.at(-1) !== top) seen.push(top)
      }
      requestAnimationFrame(look)
    }
    requestAnimationFrame(look)
  }, names)
}

/** What `watchPlaces` has kept, once two more frames are drawn. */
export async function placesDrawn(page: Page): Promise<Record<string, number[]>> {
  await page.evaluate(() => new Promise((resolve) => { requestAnimationFrame(() => requestAnimationFrame(resolve)) }))
  return page.evaluate(() => (window as unknown as Kept).__places)
}
