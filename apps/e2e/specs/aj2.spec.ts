import type { Api } from '../support/api.ts'
import { filmId } from '../support/films.ts'
import { pushesTo, registerDevice } from '../support/push.ts'
import { expect, test } from '../support/test.ts'

// AJ2 (#411): with three people, each push reaches the people it concerns and nobody else, and a
// member cannot manage money or deals. Craig (admin) and Mark (full access) keep the shelves; Sam is a
// member, seeded with a PIN by `seed_people.py`. Harbour Lights and A Winter Of Wolves are films
// no other case lends.

const day = (offset: number) => new Date(Date.now() + offset * 86400000).toISOString().slice(0, 10)

async function copyOf(api: Api, title: string): Promise<string> {
  const copies = await api.get<{ id: string }[]>(`/movies/${await filmId(api, title)}/copies`)
  const first = copies[0]
  if (!first) throw new Error(`no copy of ${title}`)
  return first.id
}

async function phoneFor(api: Api, name: string) {
  const phone = await registerDevice(api, name)
  await api.put('/notifications/preferences', {
    loansEnabled: true,
    movieNightEnabled: true,
    clearQuietHours: true,
    digestMode: false,
  })
  return phone
}

const asked = (title: string) => (push: { title?: string }) => push.title?.includes(`asked for ${title}`) === true

test('AJ2 a member asks to borrow a disc: the shelf keepers are told, and the member hears nothing of anyone else’s request', async ({ signedIn, api, db }, testInfo) => {
  const craig = await api('Craig')
  const mark = await api('Mark')
  const sam = await api('Sam')
  const [craigPhone, markPhone, samPhone] = [
    await phoneFor(craig, 'aj2-craig-phone'),
    await phoneFor(mark, 'aj2-mark-phone'),
    await phoneFor(sam, 'aj2-sam-phone'),
  ]
  const harbour = await filmId(sam, 'Harbour Lights')
  try {
    const { page } = await signedIn('Sam')
    await page.setViewportSize({ width: 375, height: 812 })
    await page.goto(`/movies/${harbour}`)
    await page.getByRole('button', { name: 'Ask to borrow', exact: true }).first().click()
    const form = page.getByRole('form', { name: 'Ask to borrow this disc' })
    await expect(form).toContainText('Whoever keeps the shelves is told.')
    await form.getByLabel('Needed by').fill(day(3))
    await form.getByRole('button', { name: 'Send request' }).click()
    await expect(page.getByText('Asked for', { exact: true }).first()).toBeVisible()
    await page.screenshot({ path: testInfo.outputPath('aj2-member-asked-375.png'), fullPage: true })

    // Craig and Mark keep the shelves: both are told. Sam asked, so Sam is not.
    await expect.poll(() => pushesTo(craigPhone).filter(asked('Harbour Lights')).length, { message: 'a push to Craig' }).toBe(1)
    await expect.poll(() => pushesTo(markPhone).filter(asked('Harbour Lights')).length, { message: 'a push to Mark' }).toBe(1)
    expect(pushesTo(samPhone).filter(asked('Harbour Lights'))).toHaveLength(0)

    // Craig asks for another disc: Mark is told, and Sam hears nothing of it.
    const craigId = (await craig.get<{ id: string }>('/auth/me')).id
    await craig.post('/loans', { collectionItemId: await copyOf(craig, 'A Winter Of Wolves'), borrowerProfileId: craigId, state: 'asked_for', neededBy: day(4) })
    await expect.poll(() => pushesTo(markPhone).filter(asked('A Winter Of Wolves')).length, { message: 'a push to Mark' }).toBe(1)
    // Every recipient is pushed in the one request, so Mark's push arriving means Sam's would have.
    expect(pushesTo(samPhone).filter(asked('A Winter Of Wolves'))).toHaveLength(0)
    expect(pushesTo(craigPhone).filter(asked('A Winter Of Wolves'))).toHaveLength(0)
  } finally {
    db.sql(`DELETE FROM loans WHERE collection_item_id IN (
      SELECT ci.id FROM collection_items ci JOIN movies m ON m.id = ci.movie_id WHERE m.title IN ('Harbour Lights', 'A Winter Of Wolves'))`)
  }
})

test('AJ2 a member has no deals or sales switches and no Deals page', async ({ signedIn }, testInfo) => {
  const { page } = await signedIn('Sam')
  await page.setViewportSize({ width: 375, height: 812 })
  await page.goto('/settings')
  await expect(page.getByRole('switch', { name: 'Loans' })).toBeVisible()
  await expect(page.getByText('A disc you borrowed is past its due date.')).toBeVisible()
  await expect(page.getByRole('switch', { name: 'Movie night' })).toBeVisible()
  for (const name of ['Deals', 'Sale seasons', 'Upcoming releases', 'Wanted list only']) {
    await expect(page.getByRole('switch', { name })).toHaveCount(0)
  }
  await page.screenshot({ path: testInfo.outputPath('aj2-member-settings-375.png'), fullPage: true })

  await page.goto('/deals')
  await expect(page).toHaveURL(/\/unauthorized$/)
})

test('a member sees the paid price, stored estimate and collection total as read-only', async ({ signedIn, api, db }) => {
  const sam = await api('Sam')
  const movie = await filmId(sam, 'Harbour Lights')
  const copy = await copyOf(sam, 'Harbour Lights')
  const originalPaid = db.scalar(`SELECT COALESCE(purchase_price::text, 'NULL') FROM collection_items WHERE id = '${copy}'`)
  if (!/^(NULL|\d+(\.\d+)?)$/.test(originalPaid)) throw new Error('Unexpected fixture purchase price')

  try {
    db.sql(`
      UPDATE collection_items SET purchase_price = 47.20 WHERE id = '${copy}';
      INSERT INTO disc_valuations (
        id, movie_id, format_code, status, price, currency, sample_size, condition_label, value_basis,
        low, high, used_median, used_count, new_count, matched, considered, basis, search_query, checked_utc, found_for
      )
      SELECT gen_random_uuid(), m.id, physical.format, 'priced', 37.21, 'GBP', 5, 'Used', 'used_quartile',
        30, 45, 37.21, 5, 0, 5, 5, 'current asking prices', 'member price browser test',
        now() AT TIME ZONE 'UTC',
        CASE WHEN m.tmdb_id IS NOT NULL THEN 'film:' || m.tmdb_id ELSE 'none' END
      FROM collection_items c JOIN movies m ON m.id = c.movie_id
      CROSS JOIN LATERAL (
        SELECT format FROM (VALUES ('4k_uhd', 1), ('blu_ray', 2), ('dvd', 3)) AS formats(format, priority)
        WHERE c.formats ? format ORDER BY priority LIMIT 1
      ) AS physical
      WHERE c.id = '${copy}';
    `)

    const { page } = await signedIn('Sam')
    await page.setViewportSize({ width: 375, height: 812 })
    await page.goto(`/movies/${movie}`)
    await expect(page.getByText('£47.20', { exact: true })).toBeVisible()
    await expect(page.getByText('£37.21', { exact: true })).toBeVisible()
    await expect(page.getByRole('button', { name: /^Edit\b/ })).toHaveCount(0)
    await expect(page.getByRole('link', { name: 'Sold listings on eBay' })).toHaveCount(0)

    const summary = await sam.get<{ total: string }>('/collection/value/summary')
    expect(Number(summary.total)).toBeGreaterThanOrEqual(37.21)
    await page.goto('/dashboard')
    const ledger = page.getByRole('list', { name: 'The collection in numbers' })
    await expect(ledger.getByText('Estimated used value')).toBeVisible()
    const total = new Intl.NumberFormat('en-GB', { style: 'currency', currency: 'GBP', maximumFractionDigits: 0 }).format(Number(summary.total))
    await expect(ledger.getByText(`≈ ${total}`, { exact: true })).toBeVisible()
  } finally {
    db.sql(`
      DELETE FROM disc_valuations WHERE movie_id = '${movie}' AND search_query = 'member price browser test';
      UPDATE collection_items SET purchase_price = ${originalPaid} WHERE id = '${copy}';
    `)
  }
})

test('AJ2 a night sent to the one person ticked reaches only them', async ({ signedIn, api }, testInfo) => {
  const craig = await api('Craig')
  const markPhone = await phoneFor(await api('Mark'), 'aj2-night-mark-phone')
  const samPhone = await phoneFor(await api('Sam'), 'aj2-night-sam-phone')

  const { page } = await signedIn('Craig')
  await page.setViewportSize({ width: 375, height: 812 })
  await page.goto('/movie-night')
  await page.getByRole('button', { name: 'Start movie night' }).click()
  await expect(page).toHaveURL(/\/movie-night\/[0-9a-f-]{36}$/)
  const night = new URL(page.url()).pathname
  try {
    // Nobody is ticked to begin with, so there is nobody to send it to yet.
    await page.getByRole('button', { name: /Ask someone/ }).click()
    const invite = page.getByRole('dialog', { name: 'Ask someone' })
    await expect(invite.getByRole('checkbox', { name: 'Mark' })).not.toBeChecked()
    await expect(invite.getByRole('checkbox', { name: 'Sam' })).not.toBeChecked()
    await expect(invite.getByRole('button', { name: 'Choose who to ask' })).toBeDisabled()
    await invite.getByRole('checkbox', { name: 'Mark' }).check()
    await page.screenshot({ path: testInfo.outputPath('aj2-send-tonight-375.png'), fullPage: true })
    await invite.getByRole('button', { name: 'Ask Mark' }).click()
    await expect(page.getByRole('list', { name: 'Who’s in' }).getByRole('listitem').filter({ hasText: 'Mark' })).toBeVisible()

    await expect.poll(() => pushesTo(markPhone).filter((push) => push.url === night).length, { message: 'a push to Mark' }).toBe(1)
    expect(pushesTo(samPhone).filter((push) => push.url === night)).toHaveLength(0)
    // Sam is still there to be asked.
    await page.getByRole('button', { name: /Ask someone/ }).click()
    await expect(invite.getByRole('checkbox', { name: 'Sam' })).toBeVisible()
  } finally {
    await craig.post(`/movie-night/${night.split('/').pop() ?? ''}/end`, {})
  }
})
