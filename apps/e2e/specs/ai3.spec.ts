import { randomUUID } from 'node:crypto'
import { expect, test } from '../support/test.ts'

// AI3 (#406): a doubtful Letterboxd diary line is a question for its own person. Mark taps the
// film he logged and the watch is recorded, keyed to its viewing id, with the line's date,
// rating and rewatch flag. Craig, who reads Mark's other questions (AE8), never sees his diary.
test('AI3 Mark records a doubtful diary watch with one tap, and only Mark sees it', async ({ signedIn, db }) => {
  const film = randomUUID()
  const other = randomUUID()
  const review = randomUUID()
  // Letterboxd viewing ids are digits, and the watch log holds them to that.
  const viewing = String(406_000_000 + Math.floor(Math.random() * 999_999))
  const mark = db.scalar("SELECT id FROM profiles WHERE display_name = 'Mark'")
  const snapshot = {
    userId: mark, viewingId: viewing, watched: '2024-03-03', title: 'AI3 Quillon', year: 2005, rating: '3.5', rewatch: true,
  }
  const wording = {
    title: 'AI3 Quillon (2005) in your diary',
    question: 'Which film did you log on 3 Mar 2024 (rated 3.5, a rewatch)?',
    evidence: 'More than one film has this name, so the diary import left this watch out.',
    choices: [
      { value: 'film1', label: 'AI3 Quillon (2005), Ada Lane', movieId: film, tmdbId: 1999461, title: 'AI3 Quillon', year: 2005 },
      { value: 'film2', label: 'AI3 Quillon (2005), Bo Reed', movieId: other, tmdbId: 1999462, title: 'AI3 Quillon', year: 2005 },
      { value: 'none', label: 'None of these' },
    ],
  }
  // No public route asks a diary question: the seeding script does, from the private export.
  db.sql(`INSERT INTO movies (id, title, original_title, year, media_type, tmdb_id) VALUES
      ('${film}', 'AI3 Quillon', 'AI3 Quillon', 2005, 'film', 1999461),
      ('${other}', 'AI3 Quillon', 'AI3 Quillon', 2005, 'film', 1999462);
    INSERT INTO assigned_reviews (id, kind, target_id, assigned_to, snapshot, wording, revision)
      VALUES ('${review}', 'diary_entry', '${randomUUID()}', '${mark}',
        '${JSON.stringify(snapshot)}'::jsonb, '${JSON.stringify(wording)}'::jsonb, 1);`)
  try {
    const craig = await signedIn('Craig')
    const everyone = craig.page.waitForResponse((r) => r.url().includes('/needs-you/reviews?allAssignees=true') && r.ok())
    await craig.page.goto('/needs-you')
    await everyone
    await expect(craig.page.getByRole('region', { name: 'Everything waiting' })).toBeVisible()
    await expect(craig.page.getByText('AI3 Quillon (2005) in your diary')).toHaveCount(0)

    const { page } = await signedIn('Mark')
    await page.setViewportSize({ width: 375, height: 812 })
    await page.goto('/needs-you')
    const card = page.getByRole('region', { name: 'AI3 Quillon (2005) in your diary' })
    await expect(card.getByText('For Mark · Needs your answer')).toBeVisible()
    const answer = card.getByRole('group', { name: 'Your answer' })
    await expect(answer.getByRole('button')).toHaveText([
      'AI3 Quillon (2005), Ada Lane', 'AI3 Quillon (2005), Bo Reed', 'None of these', 'Not sure yet',
    ])
    expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true)

    await answer.getByRole('button', { name: 'AI3 Quillon (2005), Ada Lane' }).click()
    await expect(card.getByText('For Mark · Done — the watch is recorded')).toBeVisible()
    await expect(card.getByText('Recorded answer: AI3 Quillon (2005), Ada Lane')).toBeVisible()
    expect(db.scalar(`SELECT movie_id || ' ' || watched_at || ' ' || personal_rating || ' ' || is_rewatch
      FROM watch_log WHERE user_id = '${mark}' AND letterboxd_viewing_id = '${viewing}'`)).toBe(`${film} 2024-03-03 3.5 true`)
    expect(db.scalar(`SELECT answer || ' ' || revision FROM assigned_reviews WHERE id = '${review}'`)).toBe('film1 2')
  } finally {
    db.sql(`BEGIN; SET LOCAL app.permanent_delete = 'on';
      DELETE FROM watch_log WHERE letterboxd_viewing_id = '${viewing}';
      DELETE FROM admin_actions WHERE target_table = 'assigned_reviews' AND target_id = '${review}';
      DELETE FROM assigned_reviews WHERE id = '${review}';
      DELETE FROM movies WHERE id IN ('${film}', '${other}'); COMMIT`)
  }
})
