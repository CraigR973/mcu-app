import { randomUUID } from 'node:crypto'
import { expect, test } from '../support/test.ts'

// AI2 (#406): Disc specs works shelf by shelf. Craig opens a shelf, sees what each UK page is
// (its edition or "Standard", label, release date and format), and one tap settles a disc: its
// lookup is accepted with the page he chose, by hand, for the next batch to fetch.
test('AI2 Craig settles a disc from its shelf in one tap', async ({ signedIn, db }) => {
  const film = randomUUID()
  const copy = randomUUID()
  const lookup = randomUUID()
  const standard = 'https://www.blu-ray.com/movies/AI2-Quillon-Blu-ray/406001/'
  const steelbook = 'https://www.blu-ray.com/movies/AI2-Quillon-Blu-ray/406002/'
  // No public route creates a search's results: the nightly job does, from Brave.
  db.sql(`INSERT INTO movies (id, title, original_title, year, media_type, tmdb_id)
      VALUES ('${film}', 'AI2 Quillon', 'AI2 Quillon', 1961, 'film', 1999406);
    INSERT INTO collection_items (id, movie_id, formats, section, shelf)
      VALUES ('${copy}', '${film}', '["blu_ray"]', 'Front', '1st');
    INSERT INTO spec_lookups (id, collection_item_id, status, note, attempts, found_for)
      VALUES ('${lookup}', '${copy}', 'needs_you', '2 UK editions match. Pick the one on the shelf.', 0, 'film:1999406');
    INSERT INTO spec_candidates (id, lookup_id, url, title, snippet, rank, country, format_label, edition, matches, origin) VALUES
      ('${randomUUID()}', '${lookup}', '${steelbook}', 'AI2 Quillon Blu-ray (SteelBook) (United Kingdom)',
       'AI2 Quillon Blu-ray Release Date May 2, 2011.', 0, 'United Kingdom', 'Blu-ray', 'SteelBook', true, 'search'),
      ('${randomUUID()}', '${lookup}', '${standard}', 'AI2 Quillon Blu-ray (Indicator Series) (United Kingdom)',
       'AI2 Quillon Blu-ray Release Date March 25, 2024.', 1, 'United Kingdom', 'Blu-ray', 'Indicator Series', true, 'search');`)
  try {
    const { page } = await signedIn('Craig')
    await page.setViewportSize({ width: 375, height: 812 })
    await page.goto('/specs')

    const shelf = page.getByRole('button', { name: /^Front, 1st shelf/ })
    await expect(shelf).toBeVisible()
    if ((await shelf.getAttribute('aria-expanded')) !== 'true') await shelf.click()
    const card = page.getByRole('article', { name: 'AI2 Quillon' })
    const uk = card.getByRole('list', { name: 'UK pages for AI2 Quillon' })
    await expect(uk.getByText('SteelBook', { exact: true })).toBeVisible()
    const indicator = uk.getByRole('listitem').filter({ hasText: 'Indicator · 25 Mar 2024 · Blu-ray' })
    await expect(indicator.getByText('Standard', { exact: true })).toBeVisible()
    expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true)

    await indicator.getByRole('button', { name: 'Use this page' }).click()
    await expect(card).toHaveCount(0)
    expect(db.scalar(`SELECT status || ' ' || accepted_url || ' ' || how FROM spec_lookups WHERE id = '${lookup}'`)).toBe(
      `accepted ${standard} confirmed`,
    )
  } finally {
    db.sql(`BEGIN; SET LOCAL app.permanent_delete = 'on';
      DELETE FROM spec_candidates WHERE lookup_id = '${lookup}';
      DELETE FROM spec_lookups WHERE id = '${lookup}';
      DELETE FROM collection_items WHERE id = '${copy}';
      DELETE FROM movies WHERE id = '${film}'; COMMIT`)
  }
})

// AI2 (#406): a shelf's discs whose only other UK pages are SteelBooks and the like take their
// standard release in one tap, once Craig has seen the list; and a disc marked "No UK page" can be
// put back on its shelf from the list below.
test('AI2 Craig takes a shelf’s standard release, and puts back a disc with no UK page', async ({ signedIn, db }) => {
  const [pellam, rook] = [randomUUID(), randomUUID()]
  const [pellamCopy, rookCopy] = [randomUUID(), randomUUID()]
  const [pellamLookup, rookLookup] = [randomUUID(), randomUUID()]
  const standard = 'https://www.blu-ray.com/movies/AI2-Pellam-Blu-ray/406003/'
  db.sql(`INSERT INTO movies (id, title, original_title, year, media_type, tmdb_id) VALUES
      ('${pellam}', 'AI2 Pellam', 'AI2 Pellam', 2011, 'film', 1999407),
      ('${rook}', 'AI2 Rook', 'AI2 Rook', 1987, 'film', 1999408);
    INSERT INTO collection_items (id, movie_id, formats, section, shelf) VALUES
      ('${pellamCopy}', '${pellam}', '["blu_ray"]', 'Back', '2nd'),
      ('${rookCopy}', '${rook}', '["blu_ray"]', 'Back', '2nd');
    INSERT INTO spec_lookups (id, collection_item_id, status, note, attempts, found_for) VALUES
      ('${pellamLookup}', '${pellamCopy}', 'needs_you', '2 UK editions match. Pick the one on the shelf.', 0, 'film:1999407'),
      ('${rookLookup}', '${rookCopy}', 'needs_you', 'Blu-ray.com has no UK page for this film.', 0, 'film:1999408');
    INSERT INTO spec_candidates (id, lookup_id, url, title, snippet, rank, country, format_label, edition, matches, origin) VALUES
      ('${randomUUID()}', '${pellamLookup}', '${standard}', 'AI2 Pellam Blu-ray (United Kingdom)',
       'AI2 Pellam Blu-ray Release Date May 2, 2011.', 0, 'United Kingdom', 'Blu-ray', NULL, true, 'search'),
      ('${randomUUID()}', '${pellamLookup}', 'https://www.blu-ray.com/movies/AI2-Pellam-Blu-ray/406004/',
       'AI2 Pellam Blu-ray (SteelBook) (United Kingdom)', 'AI2 Pellam Blu-ray Release Date June 4, 2012.', 1,
       'United Kingdom', 'Blu-ray', 'SteelBook', true, 'search'),
      ('${randomUUID()}', '${rookLookup}', 'https://www.blu-ray.com/movies/AI2-Rook-Blu-ray/406005/',
       'AI2 Rook Blu-ray (United States)', 'AI2 Rook Blu-ray Release Date May 2, 2011.', 0,
       'United States', 'Blu-ray', NULL, false, 'search');`)
  try {
    const { page } = await signedIn('Craig')
    await page.setViewportSize({ width: 375, height: 812 })
    await page.goto('/specs')

    const shelf = page.getByRole('button', { name: 'Back, 2nd shelf: 2 discs' })
    await expect(shelf).toBeVisible()
    if ((await shelf.getAttribute('aria-expanded')) !== 'true') await shelf.click()
    const tap = page.getByRole('region', { name: 'Standard releases on Back, 2nd shelf' })
    await tap.getByRole('button', { name: 'Check it' }).click()
    await expect(tap.getByRole('listitem')).toHaveText(['AI2 Pellam (2011): Standard · 2 May 2011 · Blu-ray'])
    await tap.getByRole('button', { name: 'Take the standard release' }).click()
    await expect(page.getByRole('article', { name: 'AI2 Pellam' })).toHaveCount(0)
    expect(db.scalar(`SELECT status || ' ' || accepted_url || ' ' || how FROM spec_lookups WHERE id = '${pellamLookup}'`)).toBe(
      `accepted ${standard} confirmed`,
    )

    const card = page.getByRole('article', { name: 'AI2 Rook' })
    await card.getByRole('button', { name: 'No UK page' }).click()
    await expect(card).toHaveCount(0)
    expect(db.scalar(`SELECT status FROM spec_lookups WHERE id = '${rookLookup}'`)).toBe('skipped')

    await page.getByRole('button', { name: /^No UK page \(\d+\)$/ }).click()
    await page.getByRole('button', { name: 'Look again at AI2 Rook' }).click()
    const back = page.getByRole('button', { name: 'Back, 2nd shelf: 1 disc' })
    await expect(back).toBeVisible()
    if ((await back.getAttribute('aria-expanded')) !== 'true') await back.click()
    await expect(card.getByText('Back for another look.', { exact: false })).toBeVisible()
    expect(db.scalar(`SELECT status FROM spec_lookups WHERE id = '${rookLookup}'`)).toBe('needs_you')
  } finally {
    db.sql(`BEGIN; SET LOCAL app.permanent_delete = 'on';
      DELETE FROM spec_candidates WHERE lookup_id IN ('${pellamLookup}', '${rookLookup}');
      DELETE FROM spec_lookups WHERE id IN ('${pellamLookup}', '${rookLookup}');
      DELETE FROM collection_items WHERE id IN ('${pellamCopy}', '${rookCopy}');
      DELETE FROM movies WHERE id IN ('${pellam}', '${rook}'); COMMIT`)
  }
})
