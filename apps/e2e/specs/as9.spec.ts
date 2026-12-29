import { randomUUID } from 'node:crypto'
import type { Page } from '@playwright/test'
import { RUN_DB } from '../harness/env.ts'
import { runPython } from '../harness/stack.ts'
import { filmLink, posters, unfold } from '../support/cinema-view.ts'
import { ADMIN, MEMBER, PHONE, phoneShots } from '../support/phone.ts'
import { expect, test as base } from '../support/test.ts'

// AS9 (CT60-02, CT60-04). In the last week of December three listings sat apart from the film two
// other cinemas showed under its own name, and films waiting for the admin's check were counted
// nowhere. Here a morning's programme is stored as the 08:00 job stores it (the same `promote` and
// `join_listings`), with TMDB's answers given: an IMAX listing and a studio's find their film, a
// short name joins the one film that goes by it, a rerun of the older film stays apart, and a
// showing after midnight is under its real date.

const DUNE = 9_000_901
const ZERO = 9_000_902
const HEXED = 9_000_903
type Morning = { tomorrow: string; after: string }

/** One morning's listings at three cinemas, stored through the refresh's own code. */
function storeTheMorning(tag: string): string {
  const code = `
import asyncio, uuid
from datetime import UTC, date, datetime, timedelta
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from src.clock import utcnow
from src.config import settings
from src.models.cinema import CinemaRefreshRun, CinemaVenue
from src.services.cinemas import store
from src.services.cinemas.domain import LONDON, Showing, Snapshot
from src.services.cinemas.join import join_listings
from src.services.cinemas.metadata import Candidate, Metadata, ReleaseEvent, fingerprint
from src.services.cinemas.venues import BY_SLUG

now = utcnow()
today = now.replace(tzinfo=UTC).astimezone(LONDON).date()
tomorrow, after = today + timedelta(days=1), today + timedelta(days=2)
opened = today - timedelta(days=9)

def tmdb(tmdb_id, title, minutes, poster):
    return Candidate(tmdb_id=tmdb_id, title=title, original_title=title, runtime=minutes, poster_path=poster,
        primary_release_date=opened, gb_theatrical=[ReleaseEvent(date=opened, type=3)])

DUNE = tmdb(${DUNE}, 'Dune: Part Three', 150, '/as9-Dune.jpg')
ZERO = tmdb(${ZERO}, 'Zero A.D.: The Birth of Christ', 115, '/as9-Zero.jpg')
HEXED = tmdb(${HEXED}, 'Hexed', 103, '/as9-Hexed.jpg')

def at(title, day, hour, minute=0, formats=(), screen=None):
    start = datetime(day.year, day.month, day.day, hour, minute, tzinfo=LONDON)
    key = f'as9:${tag}:{title}:{start.isoformat()}'
    return Showing(key, f'as9:${tag}:{title}', title, start, None, start.isoformat(), formats=formats, screen=screen)

IMAX = 'Dune: Part Three - The IMAX Experience'
listed = {
    'cineworld-silverburn': [
        (at(IMAX, tomorrow, 14, 10, screen='Screen 9'), (DUNE,)), (at(IMAX, tomorrow, 19, 45, screen='Screen 9'), (DUNE,)),
        (at('Dune: Part Three', tomorrow, 18, 30, screen='Screen 4'), (DUNE,)),
        # #470: a captioned showing, listed under its label.
        (at('Dune: Part Three - IMAX 2D (12A) - Open Caption', tomorrow, 11, 30, formats=('IMAX',), screen='Screen 9'), (DUNE,)),
        (at('ZERO A.D.', after, 17, 15), ()), (at("Disney's Hexed", tomorrow, 11), (HEXED,)),
        # A rerun TMDB could not name: its title is the new film's before the colon, and a number follows.
        (at('Dune', after, 20), ()),
    ],
    'odeon-braehead': [
        (at('Dune: Part Three', tomorrow, 20, 15), (DUNE,)), (at('Zero A.D.: The Birth of Christ', tomorrow, 16), (ZERO,)),
        (at('Hexed', tomorrow, 13), (HEXED,)),
    ],
    'vue-st-enoch': [(at('Dune: Part Three', after, 0, 30, screen='Screen 2'), (DUNE,))],
}

async def main():
    engine = create_async_engine(settings.database_url)
    async with AsyncSession(engine) as db, db.begin():
        await db.execute(update(CinemaRefreshRun).where(CinemaRefreshRun.status == 'running').values(status='abandoned'))
        run = CinemaRefreshRun(id=uuid.uuid4(), trigger='as9', adapter_version='as9', status='running', started_utc=now,
            heartbeat_utc=now, lease_expires_utc=now + timedelta(minutes=10), request_count=0, bytes_received=0, report={})
        db.add(run)
        await db.flush()
        for slug, rows in listed.items():
            venue = BY_SLUG[slug]
            days = {tomorrow} if slug == 'vue-st-enoch' else {tomorrow, after}
            records = {(venue.source, row.film_key): Metadata(source=venue.source, film_key=row.film_key, fingerprint=fingerprint(row),
                fetched_utc=now, state='candidate' if found else 'missing', rule='ac3', candidates=list(found)) for row, found in rows}
            await store.promote(db, venue, Snapshot(rows=[row for row, _ in rows], observed_dates=days, observed_utc=now),
                tomorrow, after, run.id, records)
            await db.execute(update(CinemaVenue).where(CinemaVenue.id == venue.id).values(collection_enabled=True))
        print('report', await join_listings(db, now))
        run.status, run.finished_utc = 'healthy', now
    await engine.dispose()
    print('days', tomorrow, after)
asyncio.run(main())
`
  const run = runPython(['-c', code], RUN_DB, {}, 'one morning of listings')
  expect(run.status, run.output).toBe(0)
  return run.output
}

const test = base.extend<{ morning: Morning }>({
  morning: async ({ db }, use) => {
    const tag = randomUUID().slice(0, 8)
    const was = db.scalar(`SELECT string_agg(slug, ',') FROM cinema_venues WHERE collection_enabled`)
    const said = storeTheMorning(tag)
    // Only the short name joined; the IMAX and the studio's listings found their film themselves.
    expect(said).toContain("'joined': [{'title': 'ZERO A.D.', 'source': 'cineworld', 'tmdbId': 9000902}]")
    expect(said).toContain("'apart': [{'title': 'Dune', 'source': 'cineworld', 'matches': [9000901]")
    const [, tomorrow, after] = /days (\S+) (\S+)/.exec(said) as RegExpExecArray
    try {
      await use({ tomorrow, after })
    } finally {
      db.sql(`DELETE FROM cinema_films WHERE source_key LIKE 'as9:${tag}:%';
        DELETE FROM cinema_coverage WHERE run_id IN (SELECT id FROM cinema_refresh_runs WHERE trigger = 'as9');
        DELETE FROM cinema_refresh_runs WHERE trigger = 'as9';
        UPDATE cinema_venues SET collection_enabled = (slug = ANY(string_to_array('${was}', ',')))`)
    }
  },
})

const times = (page: Page, cinema: string) => page.getByRole('listitem', { name: cinema, exact: true })

test('AS9 three listings are their film’s, their showings say IMAX, and half past midnight is the next day’s, at 390 × 844', async ({ signedIn, morning }, testInfo) => {
  const { page } = await signedIn(MEMBER)
  await page.setViewportSize(PHONE)
  await posters(page)
  await page.goto(`/movie-night/cinema?day=${morning.tomorrow}`)
  const day = page.getByRole('region', { name: /^\w{3} \d+ \w{3}$/ })
  for (const film of ['Dune: Part Three', 'Zero A.D.: The Birth of Christ', 'Hexed']) {
    await expect(day.getByRole('article', { name: film, exact: true })).toHaveCount(1)
  }
  // The rerun alone is left without a film.
  await page.goto(`/movie-night/cinema?day=${morning.after}`)
  const apart = await unfold(page, 'Not matched to a film yet')
  await expect(apart.getByRole('article', { name: 'Dune', exact: true })).toHaveCount(1)
  await expect(apart.getByRole('article')).toHaveCount(1)

  // One page with every cinema's times: the IMAX ones say so, and Vue's is under its own date.
  await filmLink(day.getByRole('article', { name: 'Dune: Part Three', exact: true }), 'Dune: Part Three').click()
  await expect(page).toHaveURL(new RegExp(`/movie-night/cinema/tmdb-${String(DUNE)}`))
  await expect(page.getByRole('heading', { name: 'Dune: Part Three', level: 1 })).toBeVisible()
  const late = page.locator(`section[aria-labelledby="day-${morning.after}"]`)
  await expect(late.getByRole('listitem', { name: 'Vue Glasgow St Enoch', exact: true })).toContainText('00:30')
  await phoneShots(signedIn, MEMBER, 'as9-after-midnight', new URL(page.url()).pathname + new URL(page.url()).search, {
    prepare: posters,
    more: 1,
    ready: async (shown) => expect(times(shown, 'Vue Glasgow St Enoch')).toContainText('00:30'),
  }, testInfo)
  await page.goto(`/movie-night/cinema/tmdb-${String(DUNE)}`)
  const cineworld = times(page, 'Cineworld Glasgow Silverburn')
  await expect(cineworld).toContainText(/14:10\s*IMAX · Screen 9/)
  // Its label is off the title, so the showing itself says it has captions (#470).
  await expect(cineworld).toContainText(/11:30\s*IMAX · Open captions · Screen 9/)
  await expect(cineworld).toContainText(/18:30\s*Screen 4/)
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true)

  await phoneShots(signedIn, MEMBER, 'as9-film', `/movie-night/cinema/tmdb-${String(DUNE)}`, {
    prepare: posters,
    more: 1,
    ready: async (shown) => expect(times(shown, 'Cineworld Glasgow Silverburn')).toContainText('IMAX'),
  }, testInfo)
  await phoneShots(signedIn, MEMBER, 'as9-joined-film', `/movie-night/cinema/tmdb-${String(ZERO)}?day=${morning.after}`, {
    prepare: posters,
    more: 1,
    ready: async (shown) => expect(shown.getByText('Showing at 2 cinemas', { exact: false })).toBeVisible(),
  }, testInfo)
})

/** The daily check's row for the review list, worked out and stored as the 08:00 job does, alone. */
function runReviewCheck(): void {
  const code = [
    'import asyncio',
    'from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine',
    'from src.clock import utcnow',
    'from src.config import settings',
    'from src.services.health_checks import REVIEW_KEY, check_cinema_review, record',
    'async def main():',
    '    engine = create_async_engine(settings.database_url)',
    '    async with AsyncSession(engine) as db:',
    '        now = utcnow()',
    '        await record(db, await check_cinema_review(db, now), now, scope=REVIEW_KEY)',
    '        await db.commit()',
    '    await engine.dispose()',
    'asyncio.run(main())',
  ].join('\n')
  const run = runPython(['-c', code], RUN_DB, {}, 'the review check')
  expect(run.status, run.output).toBe(0)
}

base('AS9 cinema films waiting over a week are one row on Home that opens their list and goes when they do, at 390 × 844', async ({ signedIn, db }, testInfo) => {
  const tag = randomUUID().slice(0, 8)
  const venue = db.scalar(`SELECT id FROM cinema_venues WHERE slug = 'gft'`)
  const candidate = (id: number, title: string, released: string, votes: number) => ({ tmdb_id: id, title, original_title: title, primary_release_date: released, gb_theatrical: [{ date: released, type: 3 }], vote_count: votes, poster_path: `/as9-${String(id)}.jpg` })
  const films = [
    { title: 'The Cat in the Hat', days: 36, found: [candidate(9_000_911, 'The Cat in the Hat', '2004-04-02', 1966), candidate(9_000_912, 'The Cat in the Hat', '2026-12-04', 68)] },
    { title: 'Gone to Earth', days: 12, found: [candidate(9_000_913, 'Gone to Earth', '1950-11-06', 40)] },
    { title: 'The Incomer', days: 1, found: [candidate(9_000_914, 'The Incomer', '2026-09-04', 50)] },
  ]
  for (const [index, film] of films.entries()) {
    const id = randomUUID()
    const evidence = JSON.stringify({
      metadata: { source: 'gft', film_key: `as9r:${tag}:${String(index)}`, fingerprint: 'a'.repeat(64), fetched_utc: '2026-11-05T08:00:00', state: 'candidate', rule: 'ac3', candidates: film.found },
      identity: { outcome: 'review', reason: 'the title matches, but nothing else agrees', corroboration: [], others: film.found.map((one) => one.tmdb_id) },
    }).replaceAll("'", "''")
    db.sql(`INSERT INTO cinema_films (id, source, source_key, title, identity_status, evidence) VALUES ('${id}', 'gft', 'as9r:${tag}:${String(index)}', '${film.title}', 'review', '${evidence}'::jsonb);
      INSERT INTO cinema_screenings (id, venue_id, film_id, source_key, identity_strength, local_date, source_local_start, starts_utc, first_seen_utc, formats, release_category, category_evidence, confirmation)
      VALUES (gen_random_uuid(), '${venue}', '${id}', 'as9r:${tag}:${String(index)}', 'opaque', (timezone('utc', now()) + interval '2 days')::date, 'x', timezone('utc', now()) + interval '2 days', timezone('utc', now()) - interval '${String(film.days)} days', '[]'::jsonb, 'unclassified', '{}'::jsonb, 'confirmed')`)
  }
  const row = (page: Page) => page.getByRole('region', { name: /Needs you/ }).getByText('has waited since', { exact: false })
  try {
    runReviewCheck()
    const said = db.scalar("SELECT message FROM health_checks WHERE check_key = 'review:cinema-films'")
    expect(said).toMatch(/^Check 2 cinema films: The Cat in the Hat has waited since \d+ \w{3}, and the rest for over a week\.$/)
    await phoneShots(signedIn, ADMIN, 'as9-home', '/dashboard', { prepare: posters, ready: async (page) => { await row(page).scrollIntoViewIfNeeded(); await expect(row(page)).toBeVisible() } }, testInfo)

    // Only the admin is asked.
    const { page: theirs } = await signedIn(MEMBER)
    await theirs.goto('/dashboard')
    await expect(theirs.getByRole('heading', { level: 1 }).first()).toBeVisible()
    await expect(theirs.getByText('has waited since', { exact: false })).toHaveCount(0)

    const { page } = await signedIn(ADMIN)
    await page.setViewportSize(PHONE)
    await posters(page)
    await page.goto('/dashboard')
    await expect(row(page)).toHaveCount(1)
    await row(page).click()
    await expect(page).toHaveURL(/\/identify#cinema-review-heading$/)
    const heading = page.getByRole('heading', { name: /^Cinema films to check/ })
    await expect(heading).toBeInViewport()
    await phoneShots(signedIn, ADMIN, 'as9-review-list', '/identify#cinema-review-heading', { prepare: posters, ready: async (shown) => expect(shown.getByRole('heading', { name: /^Cinema films to check/ })).toBeInViewport() }, testInfo)

    // Settling the two old ones clears the row at once; the new one is still on the list.
    for (const [title, pick] of [['The Cat in the Hat', 1], ['Gone to Earth', 0]] as const) {
      const card = page.getByRole('article', { name: title, exact: true })
      await card.getByRole('button', { name: /This is it/ }).nth(pick).click()
      await expect(card).toHaveCount(0)
    }
    await expect(page.getByRole('article', { name: 'The Incomer', exact: true })).toHaveCount(1)
    await page.goto('/dashboard')
    await expect(page.getByRole('heading', { level: 1 }).first()).toBeVisible()
    await expect(row(page)).toHaveCount(0)
  } finally {
    db.sql(`DELETE FROM cinema_films WHERE source_key LIKE 'as9r:${tag}:%'; DELETE FROM health_checks WHERE check_key = 'review:cinema-films'`)
  }
})
