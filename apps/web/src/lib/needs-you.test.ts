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
      kind: 'night', title: 'Craig asked you to a movie night', detail: 'Tonight. 10 films to pick from.',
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
