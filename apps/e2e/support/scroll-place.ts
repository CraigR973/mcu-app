import { expect, type Locator } from '@playwright/test'

type Tapping = Window & { placeAtTap?: number }

/**
 * Taps `target` and returns where `box` was scrolled at the tap itself: the place Back has to
 * come back to (AF4, #372).
 *
 * Read at the tap, not before it (#379). Playwright's click waits for its target to stop moving,
 * then scrolls it into view again before tapping, so a place read before the click can be one the
 * page has already left. On main's run of 14 Nov, in WebKit, the case read 857, the click moved
 * the film's link to 693 and tapped it there, and Back rightly came back to 693.
 */
export async function tapKeepingPlace(box: Locator, target: Locator): Promise<number> {
  await box.evaluate((element) => {
    window.addEventListener('click', () => { (window as Tapping).placeAtTap = element.scrollTop }, { capture: true, once: true })
  })
  await target.click()
  const place = await box.page().evaluate(() => (window as Tapping).placeAtTap)
  if (place === undefined) throw new Error('The tap never reached the page')
  return place
}

/**
 * Turns the wheel over `box`, as a reader does, until `target` starts `top` pixels below the
 * box's own top (above it, for a negative number).
 *
 * A click scrolls to a target that is off the screen by itself, and nobody's hand is in that
 * (#471). For 400 ms after Back the app holds the place it put back against everything but a
 * wheel, a touch or a key (`lib/scroll-memory.ts`). On main's run of 29 Dec, in WebKit, a tap 15
 * deals further down was scrolled to and put back three times, and the fourth try left the deal
 * half off the top of the screen.
 */
export async function wheelTo(box: Locator, target: Locator, top: number): Promise<void> {
  await box.hover()
  await expect(async () => {
    const [panel, wanted] = [await box.boundingBox(), await target.boundingBox()]
    if (!panel || !wanted) throw new Error('Nothing on the page to scroll to')
    const left = wanted.y - panel.y - top
    if (Math.abs(left) > 2) await box.page().mouse.wheel(0, left)
    expect(Math.abs(left)).toBeLessThanOrEqual(2)
  }).toPass({ timeout: 10_000 })
}
