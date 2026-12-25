import { mkdirSync } from 'node:fs'
import path from 'node:path'
import type { Page, TestInfo } from '@playwright/test'
import { E2E_DIR, PINS, type Person } from '../harness/env.ts'
import type { Session } from './test.ts'

/**
 * The close-out screenshot — AS3 (UX62-01, `docs/agent-commands/batch-verify.md`).
 *
 * Twice a fix to what a person sees was closed out on stored rows ("256 of 256 with a picture")
 * while the phone still showed grey tiles. So a batch whose acceptance names what a person sees
 * saves the screen as a phone shows it, light and dark, and reads the pictures before it closes
 * out. Run the case that calls this, then open the files:
 *
 *   pnpm --filter @mcu/e2e exec playwright test --project=chromium specs/as3.spec.ts
 *   apps/e2e/screenshots/<screen>-<light|dark>-390x844.png   (gitignored; also in the report)
 *
 * Only the harness's throwaway data is ever pictured, never live data.
 */

/** The phone the review measured on: an iPhone 12–15's CSS viewport. */
export const PHONE = { width: 390, height: 844 } as const

export const THEMES = ['light', 'dark'] as const
export type Theme = (typeof THEMES)[number]

/** Where the pictures go. Gitignored: they are read at close-out, never committed. */
export const SCREENSHOTS_DIR = path.join(E2E_DIR, 'screenshots')

/** The harness's people by role, in `PINS`' order: the admin, the keeper, a member. */
export const [ADMIN, KEEPER, MEMBER] = Object.keys(PINS) as [Person, Person, Person]

export interface PhoneShot {
  /** What must be on the screen before it is pictured: a heading, a card, a count. */
  ready: (page: Page) => Promise<void>
  /** Anything the page needs before it opens: routing the pictures the fake world has none
   *  of, say (`posters()` in `cinema-view.ts`). */
  prepare?: (page: Page) => Promise<void>
  /** How many more pictures to take, each a screen further down. The app scrolls its own
   *  panel (`main#main-content`), not the window, so Playwright's `fullPage` stops at the
   *  viewport; this scrolls the panel instead. */
  more?: number
}

/**
 * Opens `address` as `person` at 390 × 844 in the light theme and then the dark one, and saves
 * `<screen>-<theme>-390x844.png` (and `-2`, `-3`… for `more`). Returns the files written.
 *
 * **The theme is set as the app sets it,** in its own storage (`mcu-theme`, `context/theme.tsx`):
 * the app is dark by default whatever the browser's colour scheme, so emulating one alone would
 * picture dark twice. Each theme is checked on the page before it is pictured.
 */
export async function phoneShots(
  open: (person: Person) => Promise<Session>,
  person: Person,
  screen: string,
  address: string,
  shot: PhoneShot,
  testInfo: TestInfo,
): Promise<string[]> {
  mkdirSync(SCREENSHOTS_DIR, { recursive: true })
  const written: string[] = []
  for (const theme of THEMES) {
    const { context, page } = await open(person)
    await context.addInitScript((value) => localStorage.setItem('mcu-theme', value), theme)
    await page.setViewportSize(PHONE)
    await shot.prepare?.(page)
    await page.goto(address)
    await shot.ready(page)
    const dark = await page.evaluate(() => document.documentElement.classList.contains('dark'))
    if (dark !== (theme === 'dark')) throw new Error(`${screen}: the page opened ${dark ? 'dark' : 'light'}, not ${theme}`)
    for (let index = 0; index <= (shot.more ?? 0); index += 1) {
      if (index > 0) {
        await page.locator('#main-content').evaluate((panel) => panel.scrollBy(0, panel.clientHeight * 0.85))
      }
      await settled(page)
      const name = `${screen}-${theme}-${PHONE.width}x${PHONE.height}${index > 0 ? `-${index + 1}` : ''}.png`
      const file = path.join(SCREENSHOTS_DIR, name)
      await page.screenshot({ path: file })
      await testInfo.attach(name, { path: file, contentType: 'image/png' })
      written.push(file)
    }
    await context.close()
  }
  return written
}

/** Every picture in view has loaded or failed, and the fonts are in: what a phone shows. */
async function settled(page: Page): Promise<void> {
  await page.waitForFunction(() =>
    Array.from(document.images).every((image) => {
      const box = image.getBoundingClientRect()
      const inView = box.bottom > 0 && box.top < window.innerHeight
      return !inView || image.complete
    }),
  )
  await page.evaluate(() => document.fonts.ready.then(() => undefined))
}
