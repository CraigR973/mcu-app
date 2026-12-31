import { describe, expect, it } from 'vitest'

import { needsYouRows } from './needs-you'

describe('needsYouRows: closed questions (AH2, #401)', () => {
  const base = { title: 'Check Shetland Series 5', question: 'Should this copy use the series?', assignedTo: 'mark', assigneeName: 'Mark' }

  it('leaves a closed question off, as it does a resolved one', () => {
    const rows = needsYouRows(
      {
        reviews: [
          { ...base, id: 'closed', status: 'closed' },
          { ...base, id: 'resolved', status: 'resolved' },
          { ...base, id: 'answered', status: 'answered' },
        ],
      },
      { id: 'craig', role: 'admin' },
    )

    expect(rows.map((row) => row.key)).toEqual(['review:answered'])
  })
})

describe('needsYouRows: a movie night you were asked to (AL3, #422)', () => {
  const invite = (sessionId: string) => ({
    sessionId, fromName: 'Craig', withNames: [], films: 10, posters: ['/a.jpg', '/b.jpg'], plannedStart: null, createdAt: new Date().toISOString(), settledOn: null,
  })

  it('is first, the reader’s own, and opens the night', () => {
    const rows = needsYouRows(
      {
        reviews: [{ id: 'r', title: 'Check Shetland Series 5', question: 'Which series?', status: 'open', assignedTo: 'mark', assigneeName: 'Mark' }],
        nightInvites: [invite('n1'), invite('n2')],
      },
      { id: 'mark', role: 'viewer' },
    )

    expect(rows.map((row) => row.key)).toEqual(['night:n1', 'night:n2', 'review:r'])
    expect(rows[0]).toMatchObject({
      kind: 'night', title: 'Craig asked you to a movie night', detail: 'Tonight. 10 films on the list.',
      to: '/movie-night/n1', posters: ['/a.jpg', '/b.jpg'], own: true, label: 'You', ownerId: 'mark',
    })
  })

  it('keeps its place once turned down, saying who can see that (AL4)', () => {
    const rows = needsYouRows({ nightInvites: [{ ...invite('n1'), turnedDown: true }, { ...invite('n2'), settledOn: 'Heat' }] }, { id: 'mark', role: 'viewer' })
    expect(rows.map((row) => row.title)).toEqual(['Craig can see you can’t make it tonight.', 'Craig asked you to a movie night'])
    expect(rows.map((row) => row.night)).toEqual([
      { sessionId: 'n1', settled: false, turnedDown: true },
      { sessionId: 'n2', settled: true, turnedDown: false },
    ])
  })
})

describe('needsYouRows: a watchlist you were put on (AV2, #479)', () => {
  const added = { watchlistId: 'w1', name: 'Friday horrors', withNames: ['Craig', 'Sam'], films: 1 }

  it('is the last of the reader’s own, says who is on it, and opens it', () => {
    const rows = needsYouRows(
      {
        reviews: [
          { id: 'mine', title: 'A question', question: 'Which?', status: 'open', assignedTo: 'mark', assigneeName: 'Mark' },
          { id: 'theirs', title: 'Another', question: 'Which?', status: 'open', assignedTo: 'craig', assigneeName: 'Craig' },
        ],
        watchlistsAdded: [added, { ...added, watchlistId: 'w2', withNames: [], films: 0 }],
      },
      { id: 'mark', role: 'viewer' },
    )

    expect(rows.map((row) => row.key)).toEqual(['review:mine', 'watchlist:w1', 'watchlist:w2', 'review:theirs'])
    expect(rows[1]).toMatchObject({
      title: 'You were added to Friday horrors', detail: 'A watchlist with Craig and Sam · 1 film', to: '/movie-night/watchlists/w1', own: true, ownerId: 'mark',
    })
    expect(rows[2].detail).toBe('A watchlist · 0 films')
  })
})
