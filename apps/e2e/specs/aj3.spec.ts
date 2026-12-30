import { Api } from '../support/api.ts'
import { expect, settleEveryPage, test } from '../support/test.ts'

// AJ3 (#411): the way in. Craig adds Alex, a member, on the People screen and is shown a one-time
// setup link once; a second browser, with nobody signed in, opens it, chooses a PIN and lands in
// the setup wizard; Alex starts a movie night and is offered no Add a disc; the link's second use
// is refused in the one sentence; Craig pauses Alex, and Alex's next request signs Alex out.
// Each project starts from a fresh copy of the seeded database, so Alex is new in each browser.

const REFUSAL = "This setup link doesn't work. Ask for a new one."
const PIN = '6283'

test('AJ3 Craig adds Alex, who chooses a PIN through the one-time link; its second use is refused, and a pause signs Alex out', async ({ signedIn, browser }, testInfo) => {
  const { page: craig } = await signedIn('Craig')
  await craig.goto('/admin/people')
  await expect(craig.getByRole('main').getByRole('heading', { level: 1, name: 'People' })).toBeVisible()
  // The rest at a phone's width, where Craig will use it: the link opens as a bottom sheet.
  await craig.setViewportSize({ width: 375, height: 812 })
  const add = craig.getByRole('form', { name: 'Add a person' })
  await add.getByLabel('Name').fill('Alex')
  await add.getByRole('button', { name: 'Member', exact: true }).click()
  await add.getByRole('button', { name: 'Add and make a setup link' }).click()

  // Shown once: the link is in the dialog, and nowhere on the page once it is closed.
  const shown = craig.getByRole('dialog', { name: 'Setup link for Alex' })
  const link = await shown.getByLabel('Setup link').inputValue()
  expect(link).toMatch(/\/setup#[\w-]{43}$/)
  const token = new URL(link).hash.slice(1)
  await craig.screenshot({ path: testInfo.outputPath('aj3-link-shown-375.png') })
  await shown.getByRole('button', { name: 'Done' }).click()
  await expect(craig.getByRole('dialog')).toHaveCount(0)
  const alexCard = craig.getByRole('article', { name: 'Alex' })
  await expect(alexCard).toContainText('Waiting for setup')
  expect(await craig.content()).not.toContain(token)
  await alexCard.screenshot({ path: testInfo.outputPath('aj3-alex-card-375.png') })

  const elsewhere = await browser.newContext({ serviceWorkers: 'block' })
  settleEveryPage(elsewhere)
  let alexApi: Api | null = null
  let night = ''
  try {
    // A second browser opens the link: it names whose account it is and takes a PIN.
    const alex = await elsewhere.newPage()
    await alex.setViewportSize({ width: 375, height: 812 })
    await alex.goto(link)
    await expect(alex.getByRole('heading', { name: 'Welcome, Alex' })).toBeVisible()
    await alex.screenshot({ path: testInfo.outputPath('aj3-alex-setup-375.png') })
    // Out of the address bar, so the token is in no history entry.
    expect(new URL(alex.url()).hash).toBe('')
    await alex.getByLabel('Choose a PIN').fill(PIN)
    await alex.getByLabel('Same PIN again').fill(PIN)
    await alex.getByRole('button', { name: 'Set my PIN' }).click()

    // Signed in, and in the setup wizard.
    await expect(alex).toHaveURL(/\/welcome$/)
    await expect(alex.getByRole('heading', { name: 'Good to see you, Alex' })).toBeVisible()
    await alex.screenshot({ path: testInfo.outputPath('aj3-alex-wizard-375.png') })
    alexApi = new Api((await alex.evaluate(() => localStorage.getItem('mcu.accessToken'))) ?? '')
    const me = await alexApi.get<{ role: string; hasPin: boolean }>('/auth/me')
    expect([me.role, me.hasPin]).toEqual(['member', true])

    // Into the archive: a member is offered no Add a disc, in the phone's bottom bar or anywhere.
    await alex.getByRole('button', { name: 'Skip setup' }).click()
    await expect(alex).toHaveURL(/\/movies$/)
    const topBar = alex.getByRole('banner', { name: 'Top bar' })
    await expect(topBar.getByRole('heading', { name: 'The archive', level: 1 })).toBeVisible()
    const bar = alex.getByRole('navigation', { name: 'Primary mobile navigation' })
    await expect(bar.getByRole('link')).toHaveText(['Home', 'Archive', 'Movie night'])
    await expect(alex.getByRole('link', { name: 'Add a disc' })).toHaveCount(0)

    // Alex starts a movie night.
    await alex.goto('/movie-night')
    await alex.getByRole('button', { name: 'Plan a night' }).click()
    await alex.getByRole('checkbox', { name: 'Craig' }).check()
    await alex.getByRole('button', { name: 'Start and ask Craig' }).click()
    await expect(alex).toHaveURL(/\/movie-night\/[0-9a-f-]{36}$/)
    night = new URL(alex.url()).pathname.split('/').pop() ?? ''

    // The link's second use is refused, in the one sentence that does not say why.
    const third = await browser.newContext({ serviceWorkers: 'block' })
    settleEveryPage(third)
    try {
      const again = await third.newPage()
      await again.goto(link)
      await expect(again.getByText(REFUSAL)).toBeVisible()
      await expect(again.getByLabel('Choose a PIN')).toHaveCount(0)
    } finally {
      await third.close()
    }

    // The night ends while Alex can still end it.
    await alexApi.post(`/movie-night/${night}/end`, {})
    night = ''

    // Craig pauses Alex, and Alex's next request signs Alex out.
    await alexCard.getByRole('button', { name: 'Pause' }).click()
    await expect(alexCard).toContainText('Paused')
    await alex.goto('/movies')
    await expect(alex).toHaveURL(/\/login$/)
    expect(await alex.evaluate(() => localStorage.getItem('mcu.accessToken'))).toBeNull()
    await alex.screenshot({ path: testInfo.outputPath('aj3-alex-paused.png') })
  } finally {
    if (night && alexApi) await alexApi.post(`/movie-night/${night}/end`, {}).catch(() => undefined)
    await elsewhere.close()
  }
})
