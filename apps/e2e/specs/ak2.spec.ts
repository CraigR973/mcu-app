import type { Page } from '@playwright/test'
import { expect, test } from '../support/test.ts'

// AK2 (D55-02): a member's screens offer nothing outside a member's gates. Sam, a member, is
// seeded with a PIN by `seed_people.py`. Each phrase below belongs to full access: a money push, a
// title the person owns, an addition to the wanted list, a loan the person records. The walk fails
// if one appears on a member's screen. A new full-access phrase on a screen a member sees belongs
// here. The wizard's alerts step is its component test's: Sam has finished the wizard.
const FULL_ACCESS_PHRASES = [
  'price drops',
  'sale seasons',
  'loans and finds',
  'titles you own',
  'add to the shared wanted list',
  'add a title here',
  'lend or borrow',
]

/** Read once the screen has loaded: a phrase that is absent passes at once otherwise. */
async function offersNothingBeyondAMember(page: Page, screen: string) {
  const text = (await page.locator('body').innerText()).toLowerCase()
  const offered = FULL_ACCESS_PHRASES.filter(phrase => text.includes(phrase))
  expect(offered, `${screen} offers a member: ${offered.join(', ')}`).toEqual([])
}

test('AK2 a member is offered nothing outside a member’s gates: Home, the assistant, Wanted, Loans, Settings', async ({ signedIn }, testInfo) => {
  const { page } = await signedIn('Sam')
  await page.setViewportSize({ width: 375, height: 812 })

  await page.goto('/dashboard')
  await expect(page.getByRole('list', { name: 'The collection in numbers' })).toContainText('titles in the collection')
  await offersNothingBeyondAMember(page, 'Home')
  await page.screenshot({ path: testInfo.outputPath('ak2-member-home-375.png') })

  await page.goto('/assistant')
  await expect(page.getByRole('heading', { name: 'Ask about the collection' })).toBeVisible()
  await offersNothingBeyondAMember(page, 'The assistant')

  await page.goto('/wanted')
  await expect(page.getByRole('heading', { level: 1, name: 'Wanted' })).toBeVisible()
  await expect(page.getByText('Opening the wanted list')).toHaveCount(0)
  await expect(page.getByRole('button', { name: 'Add a film' })).toHaveCount(0)
  await offersNothingBeyondAMember(page, 'Wanted')

  await page.goto('/loans')
  await expect(page.getByRole('button', { name: 'Ask to borrow' })).toBeVisible()
  await expect(page.getByText('Checking the loan register')).toHaveCount(0)
  await offersNothingBeyondAMember(page, 'Loans')

  await page.goto('/settings')
  await expect(page.getByRole('switch', { name: 'Loans' })).toBeVisible()
  await offersNothingBeyondAMember(page, 'Settings')
})

// AS5 (UX62-02): the walk reaches the person page and Recent activity, which AK2's seven screens
// left out. The admin's housekeeping (an edit to a loan, here) is the admin's alone; a copy's own
// change is everyone's. Each phrase below appeared on a member's screen before AS5.
const BEFORE_AS5 = ['edited loans', 'has added no copies', 'wants nothing yet', 'your own watch history']

test('AS5 a member’s walk reaches the person page and Recent activity, worded for a member', async ({ signedIn, db }) => {
  const admin = db.scalar("SELECT id FROM profiles WHERE role = 'admin' ORDER BY display_name LIMIT 1")
  const chore = db.scalar(`INSERT INTO admin_actions (id, user_id, action_type, target_table, target_id, changes, created_at)
    VALUES (gen_random_uuid(), '${admin}', 'update', 'loans', gen_random_uuid()::text, '{}', now() at time zone 'utc') RETURNING id`)
  try {
    const { page } = await signedIn('Sam')
    await page.setViewportSize({ width: 375, height: 812 })

    await page.goto(`/people/${admin}`)
    await expect(page.getByRole('region', { name: 'Lately in the diary' })).toBeVisible()
    await offersNothingBeyondAMember(page, 'The person page')

    await page.goto('/you')
    // The feed has loaded: a list, or its empty line. Before AS5 the admin's edit was in it.
    const feed = page.locator('section[aria-labelledby="you-activity"]')
    await expect(feed.locator('ul li').or(feed.getByText('Nothing yet.', { exact: false })).first()).toBeVisible()
    await offersNothingBeyondAMember(page, 'Recent activity')
    const text = (await page.locator('body').innerText()).toLowerCase()
    expect(BEFORE_AS5.filter(phrase => text.includes(phrase)), 'Recent activity speaks to a member as before AS5').toEqual([])

    // The admin's own feed still carries it.
    const own = await signedIn('Craig')
    await own.page.goto('/you')
    await expect(own.page.locator('section[aria-labelledby="you-activity"]').getByText('edited loans')).toBeVisible()
  } finally {
    db.sql(`DELETE FROM admin_actions WHERE id = '${chore}'`)
  }
})
