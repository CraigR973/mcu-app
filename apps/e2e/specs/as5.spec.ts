import type { Page } from '@playwright/test'
import { ADMIN, MEMBER, phoneShots } from '../support/phone.ts'
import { expect, test } from '../support/test.ts'
import { world } from '../support/world.ts'

// AS5 (PV59-01, UX62-02, UX62-05, UX62-06): a member's first week. Setup said "your own watch
// history" while everyone could read every rating; a member's page reported, as a shortfall,
// copies and wants a member cannot add; a diary that read nothing was explained to nobody; the
// phone notice left out the morning reminder. Each screen is pictured at 390 × 844, light and
// dark, as the member and, where the words differ, as the admin (`batch-verify.md`).

const DISCLOSURE = 'Everyone using the app sees what you watched and your ratings.'
/** A Letterboxd name the fake world holds no diary for, so the sync reads nothing. */
const USERNAME = 'as5_empty_diary'

const heading = (name: string | RegExp) => async (page: Page) => {
  await expect(page.getByRole('heading', { name }).first()).toBeVisible()
}

test('AS5 setup, the Letterboxd step and Privacy say who sees a diary, at 390 × 844', async ({ signedIn, db }, testInfo) => {
  const member = db.scalar(`SELECT id FROM profiles WHERE display_name = '${MEMBER}'`)
  const finished = db.scalar(`SELECT onboarding_completed_at_utc FROM profiles WHERE id = '${member}'`)
  // The wizard sends anyone who has finished it on to the films, so the member starts it again.
  db.sql(`UPDATE profiles SET onboarding_completed_at_utc = NULL WHERE id = '${member}'`)
  try {
    const atStep = (step: number) => async (page: Page) => {
      await page.addInitScript((value) => localStorage.setItem('mcu:onboarding-step', value), String(step))
    }
    await phoneShots(signedIn, MEMBER, 'as5-setup-welcome', '/welcome', {
      prepare: atStep(0),
      ready: async (page) => {
        await expect(page.getByText(DISCLOSURE)).toBeVisible()
        await expect(page.getByText('keep a watch history', { exact: false })).toBeVisible()
        await expect(page.getByText('your own watch history', { exact: false })).toHaveCount(0)
      },
    }, testInfo)
    // A member's wizard: Welcome, Install, Alerts, Letterboxd…
    await phoneShots(signedIn, MEMBER, 'as5-setup-letterboxd', '/welcome', {
      prepare: atStep(3),
      ready: async (page) => {
        await expect(page.getByRole('heading', { name: 'Do you log films on Letterboxd?' })).toBeVisible()
        await expect(page.getByText(DISCLOSURE)).toBeVisible()
      },
    }, testInfo)
  } finally {
    db.sql(finished
      ? `UPDATE profiles SET onboarding_completed_at_utc = '${finished}' WHERE id = '${member}'`
      : `UPDATE profiles SET onboarding_completed_at_utc = now() at time zone 'utc' WHERE id = '${member}'`)
  }

  await phoneShots(signedIn, MEMBER, 'as5-privacy', '/privacy', {
    ready: async (page) => {
      await heading('Your watch history')(page)
      await expect(page.getByText(DISCLOSURE, { exact: false })).toBeVisible()
    },
  }, testInfo)
})

test('AS5 a member’s page is worded by access, and Recent activity keeps the admin’s chores to the admin', async ({ signedIn, db }, testInfo) => {
  const member = db.scalar(`SELECT id FROM profiles WHERE display_name = '${MEMBER}'`)
  const admin = db.scalar(`SELECT id FROM profiles WHERE display_name = '${ADMIN}'`)
  const chore = db.scalar(`INSERT INTO admin_actions (id, user_id, action_type, target_table, target_id, changes, created_at)
    VALUES (gen_random_uuid(), '${admin}', 'update', 'loans', gen_random_uuid()::text, '{}', now() at time zone 'utc') RETURNING id`)
  try {
    // The admin reads the member's page: one line for what members do not do, no shortfall.
    await phoneShots(signedIn, ADMIN, 'as5-person-member', `/people/${member}`, {
      ready: async (page) => {
        await heading(MEMBER)(page)
        await expect(page.getByText('Members don’t add copies or wants.')).toBeVisible()
        await expect(page.getByText(/has added no copies|wants nothing yet/)).toHaveCount(0)
      },
    }, testInfo)
    // The member reads the admin's page: full access's own sections, as before.
    await phoneShots(signedIn, MEMBER, 'as5-person-admin', `/people/${admin}`, {
      ready: async (page) => {
        await heading(ADMIN)(page)
        await expect(page.getByRole('region', { name: 'Wants' })).toBeVisible()
      },
      more: 1,
    }, testInfo)

    const feed = (page: Page) => page.locator('section[aria-labelledby="you-activity"]')
    await phoneShots(signedIn, MEMBER, 'as5-activity-member', '/you', {
      ready: async (page) => {
        await expect(feed(page).locator('ul li').or(feed(page).getByText('Nothing yet.', { exact: false })).first()).toBeVisible()
        await expect(feed(page).getByText('edited loans')).toHaveCount(0)
        await feed(page).scrollIntoViewIfNeeded()
      },
    }, testInfo)
    await phoneShots(signedIn, ADMIN, 'as5-activity-admin', '/you', {
      ready: async (page) => {
        await expect(feed(page).getByText('edited loans')).toBeVisible()
        await feed(page).scrollIntoViewIfNeeded()
      },
    }, testInfo)
  } finally {
    db.sql(`DELETE FROM admin_actions WHERE id = '${chore}'`)
  }
})

test('AS5 a diary that reads nothing is named to the member and to the admin, at 390 × 844', async ({ signedIn, api, db }, testInfo) => {
  world.setScenario({ letterboxd: { diaries: {} } })
  const member = db.scalar(`SELECT id FROM profiles WHERE display_name = '${MEMBER}'`)
  try {
    // Through the app's own sync, against a feed with nothing in it.
    const asMember = await api(MEMBER)
    await asMember.put('/watch-history/username', { letterboxdUsername: USERNAME })
    const sync = await asMember.post<{ run: { entries: number; error: string | null } }>('/watch-history/sync')
    expect(sync.run).toMatchObject({ entries: 0, error: null })
    expect(db.scalar(`SELECT count(*) FROM profiles WHERE id = '${member}' AND letterboxd_read_nothing_utc IS NOT NULL`)).toBe('1')

    await phoneShots(signedIn, MEMBER, 'as5-watch-history', '/settings?tab=history', {
      ready: async (page) => {
        await expect(page.getByText(`Letterboxd returned no diary entries for ${USERNAME}.`, { exact: false })).toBeVisible()
        await expect(page.getByText(DISCLOSURE, { exact: false })).toBeVisible()
      },
    }, testInfo)
    await phoneShots(signedIn, ADMIN, 'as5-people', '/admin/people', {
      ready: async (page) => {
        const card = page.getByRole('article', { name: MEMBER })
        await expect(card.getByText(/^Letterboxd returned no diary entries for their username on /)).toBeVisible()
        await expect(page.getByText(USERNAME)).toHaveCount(0)
        await card.scrollIntoViewIfNeeded()
      },
    }, testInfo)

    // A new name clears it: the empty read was of the old one.
    await asMember.put('/watch-history/username', { letterboxdUsername: `${USERNAME}_2` })
    expect(db.scalar(`SELECT count(*) FROM profiles WHERE id = '${member}' AND letterboxd_read_nothing_utc IS NOT NULL`)).toBe('0')
  } finally {
    db.sql(`UPDATE profiles SET letterboxd_username = NULL, letterboxd_read_nothing_utc = NULL WHERE id = '${member}';
      DELETE FROM letterboxd_syncs WHERE user_id = '${member}';`)
  }
})

test('AS5 the phone notice names the morning reminder first, at 390 × 844', async ({ signedIn, db }, testInfo) => {
  const member = db.scalar(`SELECT id FROM profiles WHERE display_name = '${MEMBER}'`)
  expect(db.scalar(`SELECT count(*) FROM push_subscriptions WHERE user_id = '${member}'`), 'the member has no phone in the harness').toBe('0')
  await phoneShots(signedIn, MEMBER, 'as5-phone-notice', '/dashboard', {
    ready: async (page) => {
      await expect(page.getByText('Your morning reminder, cinema trips, loans and movie nights will not reach you.', { exact: false })).toBeVisible()
    },
  }, testInfo)
})
