import type { Page } from '@playwright/test'
import { pushesTo, registerDevice } from '../support/push.ts'
import { expect, test } from '../support/test.ts'

const MOBILE = { width: 390, height: 844 }

const heading = (page: Page) => page.getByRole('heading', { level: 1 })
const idOf = (page: Page) => new URL(page.url()).pathname.split('/').pop() ?? ''

test.describe('AL5 before and after (#422)', () => {
  let nightId = ''

  test.afterEach(({ db }) => {
    if (nightId) db.sql(`DELETE FROM movie_night_sessions WHERE id = '${nightId}'`)
    nightId = ''
  })

  test('whoever started a planned night moves it or calls it off, and everyone is told', async ({ signedIn, api }, testInfo) => {
    const markPhone = await registerDevice(await api('Mark'), 'al5-mark')
    const told = () => pushesTo(markPhone).filter((push) => push.url === `/movie-night/${nightId}`).map((push) => push.title)
    // Next December, so it is always still to come.
    const year = String(new Date().getUTCFullYear() + 1)

    const craig = (await signedIn('Craig')).page
    await craig.setViewportSize(MOBILE)
    await craig.goto('/movie-night')
    await craig.getByRole('button', { name: 'Plan a night' }).click()
    await craig.getByRole('checkbox', { name: 'Mark' }).check()
    await craig.getByRole('button', { name: 'Pick a date' }).click()
    await craig.getByLabel('Date and time').fill(`${year}-12-01T20:30`)
    await craig.screenshot({ path: testInfo.outputPath('al5-pick-a-date-390.png') })
    await craig.getByRole('button', { name: 'Start and ask Mark' }).click()
    await expect(heading(craig)).toContainText(`1 Dec ${year} with Mark`)
    nightId = idOf(craig)
    const path = `/movie-night/${nightId}`

    // Mark can drop out of it, and cannot move it.
    const mark = (await signedIn('Mark')).page
    await mark.setViewportSize(MOBILE)
    await mark.goto(path)
    await expect(heading(mark)).toHaveText(new RegExp(`^Craig wants a film for \\w{3} 1 Dec ${year}$`))
    await expect(mark.getByRole('button', { name: 'Move it' })).toHaveCount(0)
    await mark.getByRole('button', { name: 'Can’t make it' }).click()
    await expect(heading(mark)).toHaveText(new RegExp(`^You can’t make it on \\w{3} 1 Dec ${year}$`))

    // Another time asks Mark again.
    await craig.getByRole('button', { name: 'Move it' }).click()
    const move = craig.getByRole('dialog', { name: 'Move it to another time' })
    await move.getByLabel('When?').fill(`${year}-12-08T19:00`)
    await craig.screenshot({ path: testInfo.outputPath('al5-move-390.png') })
    await move.getByRole('button', { name: new RegExp(`^Move it to \\w{3} 8 Dec ${year}, 19:00$`) }).click()
    await expect(move).toBeHidden()
    await expect(heading(craig)).toContainText(`8 Dec ${year} with Mark`)
    // A push names the day alone, where the screens add a year that is not this one.
    await expect.poll(() => told().at(-1)).toMatch(/^Movie night moved to \w{3} 8 Dec$/)
    await mark.goto(path)
    await expect(heading(mark)).toHaveText(new RegExp(`^Craig wants a film for \\w{3} 8 Dec ${year}$`))

    // Calling it off says who it is for, and is asked before it is done.
    await craig.getByRole('button', { name: 'End it for everyone' }).click()
    const end = craig.getByRole('dialog', { name: 'Call it off for everyone?' })
    await expect(end.getByText('Mark is told it’s off.')).toBeVisible()
    await craig.screenshot({ path: testInfo.outputPath('al5-call-it-off-390.png') })
    await end.getByRole('button', { name: 'Keep it' }).click()
    await expect(end).toBeHidden()
    await craig.getByRole('button', { name: 'End it for everyone' }).click()
    await end.getByRole('button', { name: 'Call it off' }).click()
    await expect(craig.getByText('Movie night · this one was called off')).toBeVisible()
    await expect.poll(() => told().at(-1)).toBe('Craig called off movie night')

    await craig.goto('/movie-night')
    const fold = craig.locator('details').filter({ hasText: /^Nights with no film \(\d+\)/ })
    await fold.getByText(/^Nights with no film/).click()
    await expect(fold.locator(`a[href="${path}"]`)).toContainText('Called off')
  })
})
