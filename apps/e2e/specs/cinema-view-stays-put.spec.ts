import { randomUUID } from 'node:crypto'
import { posters } from '../support/cinema-view.ts'
import { phoneShots } from '../support/phone.ts'
import { hold, placesDrawn, watchPlaces } from '../support/places.ts'
import { test as base, expect } from '../support/test.ts'

const sql = (value: unknown) => `'${String(value).replaceAll("'", "''")}'`

/** A TMDB id no other case uses. */
const TMDB = 9_300_082
const TITLE = 'Stays Put at the Pictures'
const TRIPS = '/api/v1/cinema-trips'
const PROGRAMME = '/api/v1/cinemas/films'
const WATCHED = ['All films', 'Past trips (1)']

// #482: "Your trips" arrived above the programme, and the programme above "Past trips", each pushing
// down what a finger may already be over. One film on tomorrow, a trip to it and one called off.
const test = base.extend<{ trips: void }>({
  trips: async ({ db, api }, use) => {
    const label = `stays-put:${randomUUID()}`
    const enabled = db.scalar('SELECT json_object_agg(slug, collection_enabled)::text FROM cinema_venues')
    const today = new Intl.DateTimeFormat('en-CA', { timeZone: 'Europe/London' }).format()
    const day = new Date(Date.parse(`${today}T12:00:00Z`) + 86400000).toISOString().slice(0, 10)
    const [film, showing] = [randomUUID(), randomUUID()]
    db.sql(`UPDATE cinema_venues SET collection_enabled=true WHERE slug='odeon-glasgow-quay';
      INSERT INTO cinema_coverage (id,venue_id,local_date,status,observed,complete,last_attempt_utc,last_success_utc,source_update_label)
      SELECT gen_random_uuid(), v.id, d::date, 'healthy', true, true, now() AT TIME ZONE 'utc', now() AT TIME ZONE 'utc', ${sql(label)}
      FROM cinema_venues v, generate_series(${sql(today)}::date, ${sql(today)}::date + 13, interval '1 day') d
      WHERE v.slug='odeon-glasgow-quay' ON CONFLICT (venue_id, local_date) DO NOTHING;
      INSERT INTO cinema_films (id,source,source_key,title,identity_status,evidence,original_year)
      SELECT ${sql(film)}, source, ${sql(label)}, ${sql(TITLE)}, 'verified', ${sql(JSON.stringify({ tmdbId: TMDB, posterPath: '/ac5-stays-put.jpg', year: 2026 }))}::jsonb, 2026 FROM cinema_venues WHERE slug='odeon-glasgow-quay';
      INSERT INTO cinema_screenings (id,venue_id,film_id,source_key,identity_strength,local_date,source_local_start,starts_utc,formats,booking_url,release_category,category_evidence,confirmation,last_seen_utc)
      SELECT ${sql(showing)}, id, ${sql(film)}, ${sql(label)}, 'opaque', ${sql(day)}, ${sql(`${day}T20:10:00`)}, ${sql(`${day}T20:10:00`)}, '[]'::jsonb, 'https://www.odeon.co.uk/ticketing/seat-picker/?showtimeId=stays-put', 'newRelease', '{"run":"firstRun","runReason":"first run"}'::jsonb, 'confirmed', now() AT TIME ZONE 'utc' FROM cinema_venues WHERE slug='odeon-glasgow-quay'`)
    const craig = await api('Craig')
    const markId = (await (await api('Mark')).get<{ id: string }>('/auth/me')).id
    const propose = () => craig.post<{ id: string }>('/cinema-trips', { clientRequestId: randomUUID(), filmKey: `tmdb-${TMDB}`, showingId: showing, inviteeIds: [markId] })
    try {
      await craig.post(`/cinema-trips/${(await propose()).id}/cancel`, {})
      await propose()
      await use()
    } finally {
      db.sql(`DELETE FROM cinema_trips WHERE film_key=${sql(`tmdb-${TMDB}`)}; DELETE FROM cinema_films WHERE source_key=${sql(label)};
        DELETE FROM cinema_coverage WHERE source_update_label=${sql(label)};
        UPDATE cinema_venues v SET collection_enabled=(${sql(enabled)}::json->>v.slug)::boolean`)
    }
  },
})

for (const last of [TRIPS, PROGRAMME]) {
  test(`the cinema view is drawn where it stays when ${last} answers last`, async ({ signedIn, trips: _ }) => {
    const { page } = await signedIn('Craig')
    await page.setViewportSize({ width: 390, height: 844 })
    await posters(page)
    await watchPlaces(page, WATCHED)
    const release = await hold(page, last)
    const other = page.waitForResponse((response) => new URL(response.url()).pathname === (last === TRIPS ? PROGRAMME : TRIPS))
    await page.goto('/movie-night/cinema')
    // Both are asked for at once: the first to answer does not wait for the one held.
    await other
    // Long enough for the page to have drawn that answer, if it is going to.
    if (last === PROGRAMME) await expect(page.getByRole('list', { name: 'Your trips' })).toBeVisible()
    else await page.waitForTimeout(500)
    release()
    await expect(page.getByRole('list', { name: 'Your trips' })).toBeVisible()
    await expect(page.getByRole('region', { name: 'This week' }).getByRole('article', { name: TITLE })).toBeVisible()
    await expect(page.getByText('Past trips (1)')).toBeVisible()

    const places = await placesDrawn(page)
    for (const name of WATCHED) expect(places[name], `${name} was drawn at ${JSON.stringify(places[name])}`).toHaveLength(1)
  })
}

test('the cinema view as it loads, and loaded, on a phone', async ({ signedIn, trips: _ }, testInfo) => {
  for (const [screen, path, text] of [['trips', TRIPS, 'Getting your cinema trips'], ['programme', PROGRAMME, 'Loading cinema programmes']] as const) {
    await phoneShots(signedIn, 'Craig', `cinema-view-${screen}`, '/movie-night/cinema', {
      prepare: async (page) => { await posters(page); await hold(page, path) },
      ready: async (page) => { await expect(page.getByText(text)).toBeVisible() },
    }, testInfo)
  }
  await phoneShots(signedIn, 'Craig', 'cinema-view-loaded', '/movie-night/cinema', {
    prepare: posters,
    ready: async (page) => { await expect(page.getByText('Past trips (1)')).toBeVisible() },
  }, testInfo)
})
