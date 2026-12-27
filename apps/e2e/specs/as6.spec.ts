import type { Page } from '@playwright/test'
import { ADMIN, MEMBER, PHONE, phoneShots, SCREENSHOTS_DIR } from '../support/phone.ts'
import { expect, test } from '../support/test.ts'
import path from 'node:path'

// AS6 (PV59-03, PV59-04): being told, and able to leave. The only Privacy page was about eBay;
// the People screen had no remove; a paused person stayed in Home's rows and Recent activity.
// Each screen is pictured at 390 × 844, light and dark, as the member and as the admin
// (`batch-verify.md`). The erase runs once, on a person seeded on the harness's throwaway
// database: never on live data.

const PRIVACY_LINK = 'What the app keeps about you, and how to leave'
const PRIVACY_ROW = 'Privacy, and how to leave'

const heading = (name: string | RegExp) => async (page: Page) => {
  await expect(page.getByRole('heading', { name }).first()).toBeVisible()
}

const scrolledTo = (name: string) => async (page: Page) => {
  const target = page.getByRole('heading', { name })
  await expect(target).toBeVisible()
  await target.scrollIntoViewIfNeeded()
  await target.evaluate((element) => element.scrollIntoView({ block: 'start' }))
}

/** A person of the harness's own, for this spec alone. */
function seedPerson(db: { scalar(sql: string): string }, name: string, active: boolean): string {
  return db.scalar(`INSERT INTO profiles (id, display_name, role, is_active, keeps_shelves, session_version)
    VALUES (gen_random_uuid(), '${name}', 'member', ${active}, false, 0) RETURNING id`)
}

test('AS6 the Privacy page tells a member what is kept and how to leave, linked from setup and You', async ({ signedIn, db }, testInfo) => {
  await phoneShots(signedIn, MEMBER, 'as6-privacy', '/privacy', {
    ready: heading('What the app keeps about you'),
  }, testInfo)
  await phoneShots(signedIn, MEMBER, 'as6-privacy-where', '/privacy', {
    ready: async (page) => {
      await scrolledTo('Where it goes')(page)
      await expect(page.getByText('The newest 8 of them are kept, with up to 3 more the admin made by hand before a change, and none for more than 90 days.', { exact: false })).toBeVisible()
    },
  }, testInfo)
  await phoneShots(signedIn, MEMBER, 'as6-privacy-leaving', '/privacy', {
    ready: async (page) => {
      await scrolledTo('Leaving')(page)
      await expect(page.getByText('90 days at the latest', { exact: false })).toBeVisible()
    },
  }, testInfo)

  await phoneShots(signedIn, MEMBER, 'as6-you', '/you', {
    ready: async (page) => {
      await expect(page.locator('section[aria-labelledby="you-activity"]').getByText('Loading')).toHaveCount(0)
      const link = page.getByRole('link', { name: PRIVACY_ROW })
      await expect(link).toHaveAttribute('href', '/privacy')
      await link.scrollIntoViewIfNeeded()
    },
  }, testInfo)

  const member = db.scalar(`SELECT id FROM profiles WHERE display_name = '${MEMBER}'`)
  const finished = db.scalar(`SELECT onboarding_completed_at_utc FROM profiles WHERE id = '${member}'`)
  db.sql(`UPDATE profiles SET onboarding_completed_at_utc = NULL WHERE id = '${member}'`)
  try {
    await phoneShots(signedIn, MEMBER, 'as6-setup-welcome', '/welcome', {
      prepare: async (page) => {
        await page.addInitScript(() => localStorage.setItem('mcu:onboarding-step', '0'))
      },
      ready: async (page) => {
        const link = page.getByRole('link', { name: PRIVACY_LINK })
        await expect(link).toBeVisible()
        await link.scrollIntoViewIfNeeded()
      },
    }, testInfo)
    // The link leads to the notice, and back to the app's start.
    const { page } = await signedIn(MEMBER)
    await page.addInitScript(() => localStorage.setItem('mcu:onboarding-step', '0'))
    await page.goto('/welcome')
    await page.getByRole('link', { name: PRIVACY_LINK }).click()
    await expect(page).toHaveURL(/\/privacy$/)
    await heading('Leaving')(page)
  } finally {
    db.sql(finished
      ? `UPDATE profiles SET onboarding_completed_at_utc = '${finished}' WHERE id = '${member}'`
      : `UPDATE profiles SET onboarding_completed_at_utc = now() at time zone 'utc' WHERE id = '${member}'`)
  }
})

test('AS6 a paused person leaves Home’s Most rewatched and Recent activity', async ({ signedIn, api, db }, testInfo) => {
  const name = 'AS6 Paused Viewer'
  const film = db.scalar(`SELECT id FROM movies WHERE deleted_at IS NULL ORDER BY title LIMIT 1`)
  const other = db.scalar(`SELECT id FROM movies WHERE deleted_at IS NULL ORDER BY title OFFSET 1 LIMIT 1`)
  const member = db.scalar(`SELECT id FROM profiles WHERE display_name = '${MEMBER}'`)
  const person = seedPerson(db, name, true)
  let seeded = "''"
  try {
    // The member rewatched the film too, and another three times: Home features the most
    // rewatched film, so the other one is the featured film once the paused person's viewings
    // go, and the film stays in the Most rewatched tab with only the member in it.
    seeded = db.scalar(`WITH added AS (INSERT INTO watch_log (id, movie_id, user_id, watched_at, is_rewatch) VALUES
      (gen_random_uuid(), '${film}', '${person}', '2026-12-20', false),
      (gen_random_uuid(), '${film}', '${person}', '2026-12-21', true),
      (gen_random_uuid(), '${film}', '${member}', '2026-12-18', false),
      (gen_random_uuid(), '${film}', '${member}', '2026-12-19', true),
      (gen_random_uuid(), '${other}', '${member}', '2026-12-15', false),
      (gen_random_uuid(), '${other}', '${member}', '2026-12-16', true),
      (gen_random_uuid(), '${other}', '${member}', '2026-12-17', true) RETURNING id)
      SELECT string_agg(quote_literal(id::text), ',') FROM added`)
    const admin = await api(ADMIN)
    type Row = { byPerson: { personName: string }[] }
    const names = async () =>
      (await admin.call<{ mostRewatched: Row[] }>('GET', '/highlights')).mostRewatched.flatMap((row) => row.byPerson.map((p) => p.personName))
    const feed = async () =>
      (await admin.call<{ items: { actorName: string | null }[] }>('GET', '/activity?limit=100')).items.map((item) => item.actorName)
    expect(await names()).toContain(name)
    expect(await feed()).toContain(name)

    // Paused through the app's own People screen route.
    await admin.call('POST', `/admin/people/${person}/pause`)
    expect(await names()).not.toContain(name)
    expect(await names()).toContain(MEMBER)
    expect(await feed()).not.toContain(name)

    await phoneShots(signedIn, ADMIN, 'as6-home-rewatched', '/dashboard', {
      ready: async (page) => {
        const main = page.getByRole('main')
        const tabs = main.getByRole('tablist', { name: 'Highlights' })
        await expect(tabs).toBeVisible()
        await tabs.getByRole('tab', { name: 'Most rewatched' }).click()
        await expect(main.getByRole('tabpanel').getByText(`${MEMBER} 2`)).toBeVisible()
        await expect(main.getByText(name)).toHaveCount(0)
        await tabs.evaluate((element) => element.scrollIntoView({ block: 'start' }))
      },
    }, testInfo)
    const recent = (page: Page) => page.locator('section[aria-labelledby="you-activity"]')
    await phoneShots(signedIn, ADMIN, 'as6-activity-admin', '/you', {
      ready: async (page) => {
        await expect(recent(page).locator('ul li').first()).toBeVisible()
        await expect(recent(page).getByText(name)).toHaveCount(0)
        await recent(page).scrollIntoViewIfNeeded()
      },
    }, testInfo)
  } finally {
    db.sql(`DELETE FROM watch_log WHERE user_id = '${person}' OR id::text IN (${seeded});
      DELETE FROM admin_actions WHERE target_id = '${person}';
      DELETE FROM profiles WHERE id = '${person}';`)
  }
})

test('AS6 Remove and erase: the dry run per table, then one audited transaction, on a seeded person', async ({ signedIn, db }, testInfo) => {
  const name = 'AS6 Leaver'
  const film = db.scalar(`SELECT id FROM movies WHERE deleted_at IS NULL ORDER BY title LIMIT 1`)
  const member = db.scalar(`SELECT id FROM profiles WHERE display_name = '${MEMBER}'`)
  const person = seedPerson(db, name, false)
  try {
    const trip = db.scalar(`INSERT INTO cinema_trips (id, client_request_id, proposer_id, film_key, film_title, venue_name, starts_utc)
      VALUES (gen_random_uuid(), gen_random_uuid(), '${person}', 'tmdb-891621', 'Wild Horse Nine', 'ODEON Glasgow Quay', '2027-01-09 20:10') RETURNING id`)
    db.sql(`INSERT INTO watch_log (id, movie_id, user_id, watched_at, is_rewatch) VALUES
        (gen_random_uuid(), '${film}', '${person}', '2026-12-20', false),
        (gen_random_uuid(), '${film}', '${person}', '2026-12-21', true);
      INSERT INTO cinema_trip_invitees (id, trip_id, profile_id) VALUES (gen_random_uuid(), '${trip}', '${member}');
      INSERT INTO assigned_reviews (id, kind, target_id, assigned_to, snapshot, wording)
        VALUES (gen_random_uuid(), 'diary_entry', gen_random_uuid(), '${person}', '{}', '{"title": "x", "question": "Which film?", "evidence": "", "choices": []}');
      INSERT INTO notifications (id, user_id, category, title, body) VALUES (gen_random_uuid(), '${person}', 'releases', 'A release', '');
      INSERT INTO health_checks (check_key, ok, message, checked_utc)
        VALUES ('person:${person}:notifications', false, '${name} has no phone getting notifications.', now() at time zone 'utc');
      INSERT INTO admin_actions (id, user_id, action_type, target_table, target_id, changes, created_at)
        VALUES (gen_random_uuid(), (SELECT id FROM profiles WHERE display_name = '${ADMIN}'), 'create', 'profiles', '${person}',
          '{"displayName": "${name}", "access": "member"}', now() at time zone 'utc');`)

    const card = (page: Page) => page.getByRole('article', { name })
    const openDialog = async (page: Page) => {
      await card(page).getByRole('button', { name: 'Remove and erase…' }).click()
      const dialog = page.getByRole('dialog', { name: `Remove and erase ${name}` })
      await expect(dialog.getByText('2 watches', { exact: true })).toBeVisible()
      return dialog
    }
    await phoneShots(signedIn, ADMIN, 'as6-people-paused', '/admin/people', {
      ready: async (page) => {
        await expect(card(page).getByRole('button', { name: 'Remove and erase…' })).toBeVisible()
        await card(page).scrollIntoViewIfNeeded()
      },
    }, testInfo)
    await phoneShots(signedIn, ADMIN, 'as6-erase-dry-run', '/admin/people', {
      ready: async (page) => {
        const dialog = await openDialog(page)
        await expect(dialog.getByText('their account', { exact: true })).toBeVisible()
        await expect(dialog.getByText('1 cinema trip invitation (someone else’s)', { exact: true })).toBeVisible()
        await expect(dialog.getByText('1 diary question', { exact: true })).toBeVisible()
        await expect(dialog.getByText('1 audit entry naming them', { exact: true })).toBeVisible()
        await expect(dialog.getByRole('button', { name: `Erase ${name}` })).toBeDisabled()
      },
    }, testInfo)
    // Nothing was written by looking.
    expect(db.scalar(`SELECT count(*) FROM watch_log WHERE user_id = '${person}'`)).toBe('2')

    // The erase, once, through the screen: their name typed, at the dry run's counts.
    const { page } = await signedIn(ADMIN)
    await page.setViewportSize(PHONE)
    await page.goto('/admin/people')
    const dialog = await openDialog(page)
    await dialog.getByLabel('Type their name to confirm').fill(name.toLowerCase())
    await dialog.getByRole('button', { name: `Erase ${name}` }).click()
    const done = page.getByRole('status').filter({ hasText: `${name} was erased:` })
    await expect(done).toBeVisible()
    await expect(card(page)).toHaveCount(0)
    await done.evaluate((element) => element.scrollIntoView({ block: 'center' }))
    const shot = path.join(SCREENSHOTS_DIR, `as6-people-erased-dark-${PHONE.width}x${PHONE.height}.png`)
    await page.screenshot({ path: shot })
    await testInfo.attach(path.basename(shot), { path: shot, contentType: 'image/png' })

    expect(db.scalar(`SELECT count(*) FROM profiles WHERE id = '${person}'`)).toBe('0')
    expect(db.scalar(`SELECT count(*) FROM watch_log WHERE user_id = '${person}'`)).toBe('0')
    expect(db.scalar(`SELECT count(*) FROM cinema_trips WHERE id = '${trip}'`)).toBe('0')
    expect(db.scalar(`SELECT count(*) FROM health_checks WHERE check_key LIKE 'person:${person}:%'`)).toBe('0')
    // One audit row for the erase, with counts and access; the name is nowhere in the log.
    expect(db.scalar(`SELECT count(*) FROM admin_actions WHERE target_id = '${person}' AND action_type = 'delete'
      AND changes->'erased'->>'access' = 'member' AND (changes->'erased'->'deleted'->>'watch_log')::int = 2`)).toBe('1')
    expect(db.scalar(`SELECT count(*) FROM admin_actions WHERE changes::text ILIKE '%${name}%'`)).toBe('0')
    // The member who was invited to the trip is still here.
    expect(db.scalar(`SELECT count(*) FROM profiles WHERE id = '${member}'`)).toBe('1')
  } finally {
    db.sql(`DELETE FROM admin_actions WHERE target_id = '${person}';
      DELETE FROM assigned_reviews WHERE assigned_to = '${person}';
      DELETE FROM health_checks WHERE check_key LIKE 'person:${person}:%';
      DELETE FROM profiles WHERE id = '${person}';`)
  }
})
