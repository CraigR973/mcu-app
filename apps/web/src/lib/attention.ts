import type { Attention } from '@mcu/shared'

import type { NeedsYouRowData } from './needs-you'
import { formatDayMonth } from './utils'

export type AttentionDestination = { to: string; label: string } | { advice: string }

/**
 * AA2: every health-check key has one repair destination, or honest owner guidance.
 *
 * AS1 (UX62-04): only the admin reads these rows (the attention read is admin-only), so the
 * guidance speaks to them: "Check this scheduled job in Railway", never "Ask <the admin> to …",
 * which told the one person who can act to ask themselves.
 */
export function attentionDestination(key: string, currentPersonId?: string): AttentionDestination {
  if (key === 'job:cron-specs') return { to: '/specs', label: 'Open Disc specs' }
  if (key === 'job:cron-values') return { to: '/valuation', label: 'Open Collection value' }
  if (key === 'job:cron-scrape') return { to: '/retailers', label: 'Open Retailers' }
  // AG2 (DS50-01): the weekly backup runs in GitHub Actions, not Railway; a shop asked only weekly
  // is on Retailers; TMDB details past 165 days mean the 08:00 job's TMDB refresh fell behind.
  if (key === 'job:backup') return { advice: 'Check the backup workflow’s latest run in GitHub Actions.' }
  if (key.startsWith('shop:')) return { to: '/retailers', label: 'Open Retailers' }
  if (key === 'tmdb:age') return { advice: 'Check the 08:00 job’s TMDB refresh in Railway.' }
  // #381, the ODEON fast lane: the cinema programme's own rows. The job is Railway's; a cinema's failed
  // listings need its source looked at, which the app cannot do.
  if (key.startsWith('job:') || key === 'check:stale' || key === 'cinema:job') {
    return { advice: 'Check this scheduled job in Railway.' }
  }
  // AS1 (CR56-01): a daily check that raised is a row of its own; the 08:00 job's log has why.
  if (key.startsWith('check:failed:')) return { advice: 'Check the 08:00 job’s log in Railway.' }
  if (key.startsWith('cinema:')) {
    return { advice: "Look at this cinema's listings source; the app cannot repair it." }
  }
  if (key === 'ebay:listings') return { to: '/settings?tab=ebay', label: 'Open eBay settings' }
  if (key.endsWith(':notifications')) {
    if (currentPersonId && key === `person:${currentPersonId}:notifications`) {
      return { to: '/settings?tab=notifications', label: 'Open your device settings' }
    }
    return { advice: 'Ask this person to open Settings → Notifications on their own phone.' }
  }
  if (key === 'specs:halted') return { to: '/specs', label: 'Open Disc specs' }
  if (key.endsWith(':lockout')) return { advice: 'Review the PIN lock; Settings cannot clear it.' }
  if (key === 'identify:year-doubt') return { to: '/identify#identify-doubts-heading', label: 'Open films in doubt' }
  if (key.startsWith('identify:')) return { to: '/identify', label: 'Open Identify films' }
  // AS9: the cinema films the 08:00 job could not settle, waiting over a week.
  if (key === 'review:cinema-films') return { to: '/identify#cinema-review-heading', label: 'Open Cinema films to check' }
  // AS8: one tap on Completion mends the sets; a wrong format's page is forgotten by any change
  // of the copy's format, and the nightly run then looks for the right one.
  if (key === 'sets:missing') return { to: '/insights', label: 'Refresh on Completion' }
  if (key === 'copies:page-format') {
    return { advice: 'Edit each copy, change its format and save, then change it back: it is then looked up again.' }
  }
  if (key === 'deals:freshness') return { to: '/retailers', label: 'Open Retailers' }
  if (key === 'assistant:failures') return { to: '/settings?tab=assistant', label: 'Open Assistant settings' }
  if (key === 'api:readiness') return { advice: 'Complete the server set-up.' }
  if (key === 'database:size') return { advice: 'Review the database size.' }
  return { advice: 'Review this check.' }
}

/**
 * Craig's "Needs attention" as rows of his Needs you — AF1 (#372), superseding Batch X2's row of
 * its own on Home.
 *
 * A problem the daily check found is a row labelled App, in the API's order, opening where its
 * line in Needs attention opened, or saying what to do where there is nowhere to open. A line
 * sent with "Tell Craig" is a row from its sender, in their words, with Clear. Only Craig reads
 * these: the attention read is his alone, and Mark's Needs you never asks for it.
 */
export function attentionRows(attention: Attention, readerId?: string): NeedsYouRowData[] {
  return attention.items.map((item): NeedsYouRowData => {
    if (item.noteId) {
      return {
        key: item.key,
        kind: 'note',
        title: item.body ?? item.message,
        detail: item.since ? `Tell Craig · ${formatDayMonth(item.since)}` : 'Tell Craig',
        to: null,
        poster: null,
        film: '',
        label: item.fromName ?? 'Someone',
        own: false,
        ownerId: item.fromProfileId,
        noteId: item.noteId,
      }
    }
    const destination = attentionDestination(item.key, readerId)
    // AQ3 (#446): somebody else's phone not getting notifications is theirs to fix, so it is
    // their row, under "Waiting on others", not an App row on Craig's Home.
    const theirs = item.aboutProfileId && item.aboutProfileId !== readerId ? item.aboutProfileId : null
    // AS1 (UX62-04): the reader's own phone is said to them, not in the third person by name.
    const ownPhone = readerId !== undefined && item.key === `person:${readerId}:notifications`
    // A message that already says since when ("… (since 9 Oct).") needs no second date.
    const since = item.since && !item.message.includes('since ') ? `Since ${formatDayMonth(item.since)}` : null
    const next = 'advice' in destination ? destination.advice : destination.label
    return {
      key: item.key,
      kind: 'app',
      title: ownPhone ? 'Your phone is not getting notifications.' : item.message,
      detail: since ? `${since} · ${next}` : next,
      to: 'to' in destination ? destination.to : null,
      poster: null,
      film: '',
      label: theirs ? item.aboutName ?? 'Someone' : 'App',
      own: !theirs,
      ownerId: theirs,
    }
  })
}
