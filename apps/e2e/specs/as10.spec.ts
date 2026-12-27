import type { Page } from '@playwright/test'
import { RUN_DB } from '../harness/env.ts'
import { runPython } from '../harness/stack.ts'
import { ADMIN, MEMBER, PHONE, phoneShots } from '../support/phone.ts'
import { expect, test } from '../support/test.ts'
import { world } from '../support/world.ts'

// AS10 (AI58-02, AI58-03): a reply that dropped after its first words escaped the chat loop with
// no usage row, so the daily check read green while a phone with poor signal failed every
// question. The fake model breaks the connection mid-reply (`"drop": true`), as a phone losing
// its signal does; the SDK raises its HTTP library's own ReadError.

const FIRST_WORDS = 'Here are the films on the garage shelves'
const UNREACHABLE = 'The assistant could not be reached. Try again in a moment.'
const DROPPED = 'connection error, dropped mid-reply'

/** The daily check's assistant row, worked out and stored as the 08:00 job does, alone. */
function runAssistantCheck(): void {
  const code = [
    'import asyncio',
    'from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine',
    'from src.clock import utcnow',
    'from src.config import settings',
    'from src.services.health_checks import check_assistant, record',
    'async def main():',
    '    engine = create_async_engine(settings.database_url)',
    '    async with AsyncSession(engine) as db:',
    '        now = utcnow()',
    "        await record(db, await check_assistant(db, now), now, scope='assistant:failures')",
    '        await db.commit()',
    '    await engine.dispose()',
    'asyncio.run(main())',
  ].join('\n')
  const run = runPython(['-c', code], RUN_DB, {}, 'the assistant check')
  expect(run.status, run.output).toBe(0)
}

async function askAndLoseTheSignal(page: Page): Promise<void> {
  await expect(page.getByRole('textbox', { name: 'Message to the assistant' })).toBeVisible()
  await page.getByRole('textbox', { name: 'Message to the assistant' }).fill('What is on the garage shelves?')
  await page.getByRole('button', { name: 'Send message' }).click()
  await expect(page.getByText(UNREACHABLE)).toBeVisible()
}

test('AS10 a reply that drops midway tells the person, leaves a row, and the admin’s Home names it, at 390 × 844', async ({ signedIn, db }, testInfo) => {
  world.setScenario({ anthropic: { rules: [{ lastUserContains: 'garage', text: FIRST_WORDS, drop: true }] } })
  const member = db.scalar(`SELECT id FROM profiles WHERE display_name = '${MEMBER}'`)
  try {
    const { page } = await signedIn(MEMBER)
    await page.setViewportSize(PHONE)
    await page.goto('/assistant')
    await askAndLoseTheSignal(page)
    // The first words had arrived before the connection broke.
    await expect(page.getByRole('log').getByText(FIRST_WORDS)).toBeVisible()
    await expect(page.getByText('ended before it was complete')).toHaveCount(0)

    // The failure is on record, costs nothing and is not counted against the allowance. The chat
    // stream saves its rows after its last words have gone out, so the page can say so first.
    const row = () => db.scalar(`SELECT error || '|' || stop_reason || '|' || cost_usd FROM ai_usage_log WHERE user_id = '${member}' ORDER BY created_at_utc DESC LIMIT 1`)
    await expect.poll(row).toMatch(new RegExp(`^${DROPPED}: ReadError .*\\|error\\|0(\\.0+)?$`))

    // The chat screen as a phone shows it, light and dark (each picture asks once more). Each
    // one's row is waited for before its page closes: the daily check below counts all three.
    let asked = 1
    const askOnceMore = async (shown: Page) => {
      await askAndLoseTheSignal(shown)
      asked += 1
      await expect.poll(() => db.scalar(`SELECT count(*) FROM ai_usage_log WHERE user_id = '${member}' AND error LIKE '${DROPPED}%'`)).toBe(String(asked))
    }
    await phoneShots(signedIn, MEMBER, 'as10-chat', '/assistant', { ready: askOnceMore }, testInfo)

    // The daily check sees it, and the admin's Home says what it was.
    runAssistantCheck()
    expect(db.scalar("SELECT message FROM health_checks WHERE check_key = 'assistant:failures'")).toMatch(
      new RegExp(`^A lost connection cut off the assistant's reply at .* UTC; it failed \\d+ times in the last day \\(${DROPPED}\\)\\.$`),
    )
    const rowReady = async (home: Page) => {
      const attention = home.getByRole('region', { name: /Needs you/ })
      await expect(attention.getByText("A lost connection cut off the assistant's reply", { exact: false })).toBeVisible()
    }
    await phoneShots(signedIn, ADMIN, 'as10-home', '/dashboard', { ready: rowReady }, testInfo)
  } finally {
    db.sql(`DELETE FROM health_checks WHERE check_key = 'assistant:failures';
      DELETE FROM ai_usage_log WHERE error LIKE '${DROPPED}%';`)
  }
})

test('AS10 an overload that arrives mid-reply says try again in a minute, not that the admin was told', async ({ signedIn, db }) => {
  world.setScenario({ anthropic: { rules: [{ lastUserContains: 'busy evening', text: 'Here are', errorEvent: { type: 'overloaded_error' } }] } })
  const member = db.scalar(`SELECT id FROM profiles WHERE display_name = '${MEMBER}'`)
  try {
    const { page } = await signedIn(MEMBER)
    await page.goto('/assistant')
    await page.getByRole('textbox', { name: 'Message to the assistant' }).fill('Anything for a busy evening?')
    await page.getByRole('button', { name: 'Send message' }).click()
    await expect(page.getByText('The assistant is busy right now. Try again in a minute.')).toBeVisible()
    await expect(page.getByText('has been told')).toHaveCount(0)
    // Saved after the stream's last words, as above.
    await expect.poll(() => db.scalar(`SELECT error FROM ai_usage_log WHERE user_id = '${member}' ORDER BY created_at_utc DESC LIMIT 1`)).toMatch(/^200 overloaded_error:/)
  } finally {
    db.sql("DELETE FROM ai_usage_log WHERE error LIKE '200 overloaded_error%';")
  }
})
