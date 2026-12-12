import type { Page } from '@playwright/test'
import { expect, test } from '../support/test.ts'

const BARCODE = '5051429700106' // printed on Midnight Ferry in the fake eBay

async function lookUp(page: Page, barcode: string) {
  await page.goto('/collection/add')
  // AI4 (#406): no tabs; the scan is the first thing on the screen. The typed digits take the
  // same road a camera hit does (the camera itself is a real-device check: OWNER-ACTIONS 1d).
  await page.getByRole('button', { name: 'Type the barcode digits instead' }).click()
  await page.getByLabel('Barcode digits').fill(barcode)
  await page.getByRole('button', { name: 'Look up' }).click()
}

test.describe('add via scan', () => {
  test('a barcode finds the film on eBay and TMDB, the person confirms it, and the disc is added', async ({ signedIn }) => {
    const { page } = await signedIn('Craig')
    await lookUp(page, BARCODE)

    // Nothing is added until the person has looked at the film and said so.
    await expect(page.getByText('Is this the disc?')).toBeVisible()
    await expect(page.getByText('Midnight Ferry', { exact: true })).toBeVisible()
    await page.getByRole('button', { name: 'Yes, this is it' }).click()

    // AE1: a new copy has no format until one is known. AI4: the fake shop's three listings all
    // say Blu-ray, so the scan knows it, ticks it and says why.
    await expect(page.getByRole('button', { name: 'Blu-ray', exact: true })).toHaveAttribute('aria-pressed', 'true')
    await expect(page.getByText('Ticked from the shop listings. Tick two only for a combo pack.')).toBeVisible()
    await page.getByRole('group', { name: 'Section' }).getByRole('button', { name: 'Garage', exact: true }).click()
    await page.getByRole('textbox', { name: 'Location' }).fill('Garage top shelf')
    await page.getByRole('button', { name: 'Add to Garage · Garage top shelf', exact: true }).click()

    // AI4: the page stays for the next disc, says what went in, and opens the film from there.
    const added = page.getByRole('status').filter({ hasText: 'Added Midnight Ferry' })
    await expect(added).toContainText('Blu-ray · Garage · Garage top shelf')
    await added.getByRole('link', { name: 'Open film' }).click()
    const film = page.getByRole('main')
    await expect(film.getByRole('heading', { name: 'Midnight Ferry', level: 1 })).toBeVisible()
    await expect(film.getByText('1 owned copy')).toBeVisible()
    await expect(film.getByText('Garage top shelf')).toBeVisible()
  })

  test('a barcode already on a copy says so, naming the film, instead of adding a second', async ({ signedIn, api }) => {
    const salted = '5022222333341'
    const craig = await api('Craig')
    await craig.post('/collection', {
      tmdbId: 1202,
      barcode: salted,
      formats: ['blu_ray'],
      section: 'Front',
      shelf: '1st shelf',
      hasPlaybackIssues: false,
    })

    const { page } = await signedIn('Mark')
    await lookUp(page, salted)
    await expect(page.getByText(/already/i).first()).toBeVisible()
    await expect(page.getByText('The Salt Road').first()).toBeVisible()
  })
})
