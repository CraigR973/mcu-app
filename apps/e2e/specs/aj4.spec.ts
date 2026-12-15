import type { Browser, Page } from '@playwright/test'

import { Api } from '../support/api.ts'
import { expect, settleEveryPage, test } from '../support/test.ts'
import { storedZip } from '../support/zip.ts'

// AJ4 (#417): a new person's Letterboxd history, for those who use it. Robin, a member, says
// yes in the setup wizard, gives a username, uploads a made-up export and sees the plan: two
// films to log and one to ask about, a title TMDB holds twice in one year
// (`apps/api/tests/outside_world/catalogue.py`). Robin brings them in and finds the question in
// Needs you. Quinn, who does not use Letterboxd, skips the step: no username, so never synced.
// Each project starts from a fresh copy of the seeded database, so both are new in each browser.

const PIN = '6283'
const BASE62 = '0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ'

/** A diary entry's short link, as Letterboxd's export gives it: base 62 of ten times the
 *  viewing id, plus 1 for a diary entry. */
function link(viewingId: number): string {
  let number = BigInt(viewingId) * 10n + 1n
  let code = ''
  while (number > 0n) {
    code = BASE62[Number(number % 62n)] + code
    number /= 62n
  }
  return `https://boxd.it/${code}`
}

function exportOf(rows: [string, number, number, string][]): Buffer {
  const header = 'Date,Name,Year,Letterboxd URI,Rating,Rewatch,Tags,Watched Date\n'
  const diary =
    header + rows.map(([title, year, viewing, watched]) => `${watched},${title},${year},${link(viewing)},4,,,${watched}\n`).join('')
  return storedZip({
    'profile.csv': 'Date Joined,Username\n2020-01-01,robin\n',
    'diary.csv': diary,
    // Entries the person removed: never read.
    'deleted/diary.csv': `${header}2024-01-02,Juniper Signal,2013,${link(880001)},,,,2024-01-02\n`,
    'reviews.csv': 'Date,Name,Year,Letterboxd URI,Rating,Review\n',
  })
}

/** Craig adds a member; a second browser at a phone's width opens the link and sets a PIN. */
async function newMember(craig: Api, browser: Browser, name: string): Promise<{ page: Page; close: () => Promise<void> }> {
  const issued = await craig.call<{ setupToken: string }>('POST', '/admin/people', { displayName: name, access: 'member' })
  const context = await browser.newContext({ serviceWorkers: 'block' })
  settleEveryPage(context)
  const page = await context.newPage()
  await page.setViewportSize({ width: 375, height: 812 })
  await page.goto(`/setup#${issued.setupToken}`)
  await page.getByLabel('Choose a PIN').fill(PIN)
  await page.getByLabel('Same PIN again').fill(PIN)
  await page.getByRole('button', { name: 'Set my PIN' }).click()
  await expect(page.getByRole('heading', { name: `Good to see you, ${name}` })).toBeVisible()
  return { page, close: () => context.close() }
}

/** A member's wizard: Welcome, Install, Alerts, then Letterboxd. Each Continue waits for the
 *  next step's heading, so the Letterboxd step is never clicked past. */
async function toTheLetterboxdStep(page: Page): Promise<void> {
  for (const next of ['Add it to your device', 'Know when something changes', 'Do you log films on Letterboxd?']) {
    await page.getByRole('button', { name: 'Continue' }).click()
    await expect(page.getByRole('heading', { name: next })).toBeVisible()
  }
}

async function apiOf(page: Page): Promise<Api> {
  return new Api((await page.evaluate(() => localStorage.getItem('mcu.accessToken'))) ?? '')
}

test('AJ4 Robin uses Letterboxd: a username in the wizard, the export planned, brought in, and its doubtful line in Needs you', async ({ api, browser }, testInfo) => {
  const craig = await api('Craig')
  const robin = await newMember(craig, browser, 'Robin')
  try {
    const page = robin.page
    await toTheLetterboxdStep(page)
    await page.getByRole('button', { name: 'Yes, I use Letterboxd' }).click()
    await page.getByLabel('Letterboxd username').fill('robin_watches')
    await page.getByRole('button', { name: 'Save username' }).click()
    await expect(page.getByText('Syncing robin_watches each week.')).toBeVisible()

    await page.getByLabel('Letterboxd export file').setInputFiles({
      name: 'letterboxd-robin-2025-12-15-utc.zip',
      mimeType: 'application/zip',
      buffer: exportOf([
        ['Juniper Signal', 2013, 7_100_001, '2025-02-01'],
        ['Marigold Causeway', 1989, 7_100_002, '2025-02-03'],
        ['Bellwether Point', 2016, 7_100_003, '2025-02-05'],
      ]),
    })
    const plan = page.getByRole('list', { name: 'What your diary holds' })
    await expect(plan).toContainText('3 entries in your diary')
    await expect(plan).toContainText('2 watches to log')
    await expect(plan).toContainText('1 film to ask you about, in Needs you')
    await page.screenshot({ path: testInfo.outputPath('aj4-plan-375.png'), fullPage: true })

    await page.getByRole('button', { name: 'Bring them in' }).click()
    await expect(page.getByText('Logged 2 watches.')).toBeVisible()
    await expect(page.getByText(/1 question is waiting for you in/)).toBeVisible()
    await page.screenshot({ path: testInfo.outputPath('aj4-done-375.png'), fullPage: true })

    const robinApi = await apiOf(page)
    const status = await robinApi.call<{ letterboxdUsername: string | null; watchCount: number }>('GET', '/watch-history/status')
    expect([status.letterboxdUsername, status.watchCount]).toEqual(['robin_watches', 2])

    await page.getByRole('button', { name: 'Skip setup' }).click()
    await expect(page).toHaveURL(/\/movies$/)
    await page.goto('/needs-you')
    await expect(page.getByRole('heading', { level: 2, name: 'Bellwether Point (2016) in your diary' })).toBeVisible()
    // The two films TMDB holds by that name in 2016, told apart by their directors.
    const answer = page.getByRole('group', { name: 'Your answer' })
    await expect(answer).toContainText('Ada Voss')
    await expect(answer).toContainText('Milo Grant')
    await page.screenshot({ path: testInfo.outputPath('aj4-needs-you-375.png'), fullPage: true })
  } finally {
    await robin.close()
  }
})

test('AJ4 Quinn does not use Letterboxd: the step is skipped, nothing is stored, and nothing is synced', async ({ api, browser }) => {
  const craig = await api('Craig')
  const quinn = await newMember(craig, browser, 'Quinn')
  try {
    const page = quinn.page
    await toTheLetterboxdStep(page)
    await page.getByRole('button', { name: 'No, skip this' }).click()
    await expect(page.getByRole('heading', { name: 'Choose the room lighting' })).toBeVisible()

    const status = await (await apiOf(page)).call<{ letterboxdUsername: string | null; lastSync: unknown; watchCount: number }>(
      'GET',
      '/watch-history/status',
    )
    expect([status.letterboxdUsername, status.lastSync, status.watchCount]).toEqual([null, null, 0])
  } finally {
    await quinn.close()
  }
})
