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
