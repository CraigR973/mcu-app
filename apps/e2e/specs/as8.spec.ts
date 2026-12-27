import { randomUUID } from 'node:crypto'
import type { Page } from '@playwright/test'
import { RUN_DB } from '../harness/env.ts'
import { runPython } from '../harness/stack.ts'
import { ADMIN, PHONE, phoneShots } from '../support/phone.ts'
import { expect, test } from '../support/test.ts'
import { world } from '../support/world.ts'

// AS8 (CT60-01, CT60-03). Seven completion sets were each short of a film on the shelf because
// TMDB's list of a person's shorts named it, and nothing said so; and a copy changed from Blu-ray
// to 4K went on showing the Blu-ray's disc details. Here TMDB's list names an owned feature as it
// did North by Northwest: the daily check names the film, one tap puts it back, and the refresh
// says what a rule left out and why.

/** The daily check's sets row, worked out and stored as the 08:00 job does, alone. */
function runSetsCheck(): void {
  const code = [
    'import asyncio',
    'from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine',
    'from src.clock import utcnow',
    'from src.config import settings',
    'from src.services.health_checks import SETS_KEY, check_completion_sets, record',
    'async def main():',
    '    engine = create_async_engine(settings.database_url)',
    '    async with AsyncSession(engine) as db:',
    '        now = utcnow()',
    '        await record(db, await check_completion_sets(db, now), now, scope=SETS_KEY)',
    '        await db.commit()',
    '    await engine.dispose()',
    'asyncio.run(main())',
  ].join('\n')
  const run = runPython(['-c', code], RUN_DB, {}, 'the sets check')
  expect(run.status, run.output).toBe(0)
}

test('AS8 an owned film missing from its director’s set is on Home until one tap puts it back, at 390 × 844', async ({ signedIn, db }, testInfo) => {
  const person = 990_801
  const name = `AS8 Director ${randomUUID().slice(0, 6)}`
  const films = db
    .scalar(
      `SELECT string_agg(m.id || '|' || m.tmdb_id || '|' || coalesce(m.runtime_minutes, 0) || '|' || m.title, E'\\n' ORDER BY m.title)
         FROM (SELECT DISTINCT m.id, m.tmdb_id, m.runtime_minutes, m.title FROM movies m JOIN collection_items c ON c.movie_id = m.id
               WHERE c.deleted_at IS NULL AND m.deleted_at IS NULL AND m.media_type = 'film' AND m.tmdb_id IS NOT NULL ORDER BY m.title LIMIT 4) m`,
    )
    .split('\n')
    .map((line) => line.split('|'))
    .map(([id, tmdbId, minutes, title]) => ({ id, tmdbId: Number(tmdbId), minutes: Number(minutes), title }))
  expect(films).toHaveLength(4)
  const [lost, short, ...kept] = films
  db.sql(`UPDATE movies SET runtime_minutes = 137 WHERE id = '${lost.id}';
    UPDATE movies SET runtime_minutes = 12 WHERE id = '${short.id}';
    ${films.map((film) => `INSERT INTO movie_credits (id, movie_id, person_name, tmdb_person_id, role) VALUES (gen_random_uuid(), '${film.id}', '${name}', ${String(person)}, 'director');`).join('\n')}`)
  /** The set as a refresh before AS8 left it: short of two films, and saying nothing of why. */
  const stale = () =>
    db.sql(`DELETE FROM completion_sets WHERE set_key = '${String(person)}';
      INSERT INTO completion_sets (id, set_type, set_key, set_name, member_tmdb_ids, metadata, last_refreshed)
      VALUES (gen_random_uuid(), 'director', '${String(person)}', '${name}', ARRAY[${kept.map((film) => film.tmdbId).join(',')}]::integer[], '{"members": []}'::jsonb, timezone('utc', now()) - interval '3 days')`)
  world.setScenario({
    tmdb: {
      people: [
        {
          id: person,
          name,
          crew: films.map((film) => ({ id: film.tmdbId, title: film.title, release_date: '1959-08-06', vote_count: 4813, job: 'Director' })),
          shorts: [lost.tmdbId, short.tmdbId],
        },
      ],
    },
  })
  const row = (page: Page) => page.getByRole('region', { name: /Needs you/ }).getByText("missing from Completion's sets", { exact: false })
  try {
    stale()
    runSetsCheck()
    // The real short is named by its own record; the feature by nothing, so it is the one missing.
    const said = db.scalar("SELECT message FROM health_checks WHERE check_key = 'sets:missing'")
    expect(said).toContain("1 owned film is missing from Completion's sets")
    expect(said).toContain(lost.title)
    await phoneShots(signedIn, ADMIN, 'as8-home', '/dashboard', { ready: async (page) => expect(row(page)).toBeVisible() }, testInfo)

    const { page } = await signedIn(ADMIN)
    await page.setViewportSize(PHONE)
    await page.goto('/dashboard')
    await row(page).click()
    await expect(page).toHaveURL(/\/insights$/)
    const set = page.getByRole('button', { name: new RegExp(name) })
    await expect(set).toContainText('2 of 2')
    await page.getByRole('button', { name: 'Refresh from TMDB' }).click()
    await expect(page.getByText(/^Refreshed — /)).toBeVisible()
    await expect(set).toContainText('3 of 3')
    await page.getByText('1 film you own was left out, and why').click()
    await expect(page.getByRole('listitem').filter({ hasText: '40 minutes or less' })).toContainText(`${short.title} (`)
    await expect(page.getByText('their set still does not have them')).toHaveCount(0)
    await page.goto('/dashboard')
    await expect(page.getByRole('heading', { level: 1 }).first()).toBeVisible()
    await expect(row(page)).toHaveCount(0)
    expect(db.scalar("SELECT ok FROM health_checks WHERE check_key = 'sets:missing'")).toBe('True')

    await phoneShots(signedIn, ADMIN, 'as8-completion', '/insights', {
      ready: async (shown) => {
        await shown.getByRole('button', { name: 'Refresh from TMDB' }).click()
        await shown.getByText('1 film you own was left out, and why').click()
        await expect(shown.getByText('40 minutes or less')).toBeVisible()
      },
    }, testInfo)
  } finally {
    db.sql(`DELETE FROM completion_sets WHERE set_key = '${String(person)}';
      DELETE FROM movie_credits WHERE tmdb_person_id = ${String(person)};
      DELETE FROM health_checks WHERE check_key = 'sets:missing';
      UPDATE movies SET runtime_minutes = nullif(${String(lost.minutes)}, 0) WHERE id = '${lost.id}';
      UPDATE movies SET runtime_minutes = nullif(${String(short.minutes)}, 0) WHERE id = '${short.id}';`)
  }
})

test('AS8 a Blu-ray changed to 4K stops showing the Blu-ray’s disc details, at 390 × 844', async ({ signedIn, db }, testInfo) => {
  const movie = randomUUID()
  const copy = randomUUID()
  const title = `AS8 Shutter ${movie.slice(0, 6)}`
  const url = `https://www.blu-ray.com/movies/AS8-Shutter-Blu-ray/${String(Date.now() % 1_000_000)}/`
  db.sql(`INSERT INTO movies (id, title, original_title, year, media_type) VALUES ('${movie}', '${title}', '${title}', 2010, 'film');
    INSERT INTO collection_items (id, movie_id, formats, sub_category, release_label, region_code, video_specs, audio_specs, special_features, specs_source_url, specs_fetched_at_utc)
    VALUES ('${copy}', '${movie}', '["blu_ray"]', 'Thriller', 'Paramount Pictures', 'B', '{"codec": "MPEG-4 AVC", "resolution": "1080p"}', '[{"format": "DTS-HD MA", "channels": "5.1", "language": "English"}]', '["Commentary"]', '${url}', timezone('utc', now()));
    INSERT INTO spec_lookups (id, collection_item_id, found_for, status, accepted_url, how, attempts) VALUES (gen_random_uuid(), '${copy}', 'x', 'done', '${url}', 'auto', 0);`)
  try {
    const { page } = await signedIn(ADMIN)
    await page.setViewportSize(PHONE)
    await page.goto(`/movies/${movie}`)
    await expect(page.getByText('Paramount Pictures')).toBeVisible()
    await phoneShots(signedIn, ADMIN, 'as8-disc-before', `/movies/${movie}`, { ready: async (shown) => shown.getByText('Paramount Pictures').scrollIntoViewIfNeeded() }, testInfo)

    await page.getByRole('button', { name: /^Edit/ }).last().click()
    const formats = page.getByRole('group', { name: /Format/ })
    await formats.getByRole('button', { name: /4K/ }).click()
    await formats.getByRole('button', { name: /^Blu-ray/ }).click()
    await page.getByRole('button', { name: /^Save/ }).click()
    await expect(page.getByText('Paramount Pictures')).toHaveCount(0)
    expect(db.scalar(`SELECT formats::text || '|' || coalesce(release_label, '-') || '|' || coalesce(specs_source_url, '-') FROM collection_items WHERE id = '${copy}'`)).toBe('["4k_uhd"]|-|-')
    expect(Number(db.scalar(`SELECT count(*) FROM spec_lookups WHERE collection_item_id = '${copy}'`))).toBe(0)

    const after = async (shown: Page) => {
      await shown.getByText('Location not recorded').scrollIntoViewIfNeeded()
      await expect(shown.getByText('Paramount Pictures')).toHaveCount(0)
    }
    await phoneShots(signedIn, ADMIN, 'as8-disc-after', `/movies/${movie}`, { ready: after }, testInfo)
    const history = async (shown: Page) => shown.getByText('Disc details from').scrollIntoViewIfNeeded()
    await phoneShots(signedIn, ADMIN, 'as8-disc-history', `/movies/${movie}`, { ready: history }, testInfo)
  } finally {
    db.sql(`SET app.permanent_delete = 'on'; DELETE FROM admin_actions WHERE target_id = '${copy}'; DELETE FROM collection_items WHERE id = '${copy}'; DELETE FROM movies WHERE id = '${movie}';`)
  }
})
