// @vitest-environment happy-dom
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { cleanup, fireEvent, render, screen, within } from '@testing-library/react'
import { MemoryRouter } from 'react-router'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import type { AssignedReview } from '@mcu/shared'

const auth = vi.hoisted(() => ({ role: 'viewer' }))
const api = vi.hoisted(() => ({ fetchAssignedReviews: vi.fn(), answerReview: vi.fn(), fetchReviewProposals: vi.fn(), assignReview: vi.fn(), fetchNeedsYou: vi.fn(), closeReview: vi.fn(), reopenReview: vi.fn(), fetchAttention: vi.fn() }))
vi.mock('@/context/auth', () => ({ useAuth: () => ({ profile: { id: 'mark', role: auth.role } }) }))
vi.mock('@/lib/api', async original => ({ ...(await original<typeof import('@/lib/api')>()), ...api }))
const nights = vi.hoisted(() => ({ rateViewing: vi.fn(), sayCantMakeIt: vi.fn(), sayWatched: vi.fn() }))
vi.mock('@/lib/movie-night-api', () => nights)
import { createQueryClient } from '@/lib/query-client'
import AssignedReviewsPage from './AssignedReviewsPage'

const review: AssignedReview = {
  id: '0b6ccc42-9b9c-4e85-8d81-f476772e997a', kind: 'titanic_disc',
  targetId: '3c8bb48b-ac07-4157-bf70-b31c0afc9681', assignedTo: '30738655-a32f-4004-815d-f4e753c3235b',
  assigneeName: 'Mark', movieId: '8e25a5a4-ffcd-496d-aefc-d3cc9a5d8d67', title: "Check Titanic's Blu-ray",
  question: 'Is this disc Titanic (1953) or Titanic (1997)?', evidence: 'Inspect this physical disc.',
  choices: [{ value: '1953', label: 'Titanic (1953)' }, { value: '1997', label: 'Titanic (1997)' }, { value: 'unsure', label: 'Not sure yet' }],
  revision: 1, answer: null, answeredAt: null, status: 'open', canAnswer: true,
  closedAt: null, closedByName: null, canClose: false, canReopen: false,
}

function show(client = new QueryClient({ defaultOptions: { queries: { retry: false }, mutations: { retry: false } } })) {
  render(<QueryClientProvider client={client}><MemoryRouter><AssignedReviewsPage /></MemoryRouter></QueryClientProvider>)
}
beforeEach(() => {
  auth.role = 'viewer'
  api.fetchAssignedReviews.mockResolvedValue([review])
  api.answerReview.mockResolvedValue({ ...review, revision: 2, answer: 'unsure' })
  api.fetchNeedsYou.mockResolvedValue({ items: [], trips: [], reviews: [] })
  api.fetchAttention.mockResolvedValue({ items: [], checkedAt: null })
})
afterEach(() => { cleanup(); vi.resetAllMocks() })

it('records an uncertain observation with the shown revision, without an identity action', async () => {
  show()
  const card = await screen.findByRole('region', { name: "Check Titanic's Blu-ray" })
  expect(within(card).getByRole('link', { name: 'Inspect the film and copies' }).getAttribute('href')).toBe(`/movies/${review.movieId}`)
  expect(within(card).getByRole('button', { name: 'Save observation' }).hasAttribute('disabled')).toBe(true)
  fireEvent.click(within(card).getByRole('radio', { name: 'Not sure yet' }))
  fireEvent.click(within(card).getByRole('button', { name: 'Save observation' }))
  await vi.waitFor(() => expect(api.answerReview).toHaveBeenCalledWith(review.id, 1, 'unsure'))
  expect(api.assignReview).not.toHaveBeenCalled()
  expect(api.fetchAssignedReviews).toHaveBeenCalledWith(false)
  expect(screen.queryByRole('button', { name: 'Check current targets' })).toBeNull()
})

it('shows a changed target honestly and offers no answer form', async () => {
  api.fetchAssignedReviews.mockResolvedValue([{ ...review, status: 'changed', canAnswer: false }])
  show()
  expect(await screen.findByText('For Mark · The record changed — needs another look')).not.toBeNull()
  expect(screen.queryByRole('radio')).toBeNull()
})

it('lets Craig inspect an answer without answering on Mark’s behalf or assigning on read', async () => {
  auth.role = 'admin'
  api.fetchAssignedReviews.mockResolvedValue([{ ...review, status: 'answered', answer: '1997', canAnswer: false }])
  show()
  expect(await screen.findByText('Recorded answer: Titanic (1997)')).not.toBeNull()
  expect(api.fetchAssignedReviews).toHaveBeenCalledWith(true)
  expect(screen.queryByRole('radio')).toBeNull()
  expect(api.fetchReviewProposals).not.toHaveBeenCalled()
  expect(api.assignReview).not.toHaveBeenCalled()
})

it('does not present a failed review read as an empty queue', async () => {
  api.fetchAssignedReviews.mockRejectedValue(new Error('Unavailable'))
  show()
  expect(await screen.findByText('Could not load reviews')).not.toBeNull()
  expect(screen.queryByText('No assigned reviews')).toBeNull()
})

it('no longer carries the assigning control, for either person (AG3, UX54-03)', async () => {
  auth.role = 'admin'
  show()
  await screen.findByRole('region', { name: 'Everything waiting' })
  expect(screen.queryByRole('button', { name: 'Check current targets' })).toBeNull()
  expect(api.fetchReviewProposals).not.toHaveBeenCalled()
})

it('lists everything waiting for both, labelled, the reader’s own first (AE8)', async () => {
  api.fetchNeedsYou.mockResolvedValue({
    items: [{
      kind: 'handOver', loanId: 'loan-1', movieId: 'film-1', movieTitle: 'The Thing', posterPath: null, locationLabel: 'Front 2nd',
      borrowerName: 'Mark', borrowerIsYou: false, lentDate: null, returnedDate: null, neededBy: null, dueDate: null,
      daysOverdue: null, daysOut: null, owner: { profileId: 'craig', name: 'Craig' },
    }],
    trips: [],
    reviews: [{ ...review, assignedTo: 'mark' }],
  })
  show()
  const all = await screen.findByRole('region', { name: 'Everything waiting' })
  const rows = (await within(all).findAllByRole('listitem')).map((li) => li.textContent ?? '')
  expect(rows[0]).toContain("Check Titanic's Blu-ray")
  expect(rows[0]).toMatch(/You$/)
  expect(rows[1]).toContain('Craig to hand over The Thing')
  expect(rows[1]).toMatch(/Craig$/)
})


it('splits it into Yours and Waiting on others, which Home no longer shows (AQ2, #445)', async () => {
  api.fetchNeedsYou.mockResolvedValue({
    items: [{
      kind: 'putBack', loanId: 'loan-2', movieId: 'film-2', movieTitle: 'Halloween', posterPath: null, locationLabel: 'Front 2nd',
      borrowerName: 'Craig', borrowerIsYou: false, lentDate: '2026-11-22', returnedDate: '2026-12-15', neededBy: null, dueDate: null,
      daysOverdue: null, daysOut: null, owner: { profileId: 'mark', name: 'Mark' },
    }, {
      kind: 'handOver', loanId: 'loan-1', movieId: 'film-1', movieTitle: 'The Thing', posterPath: null, locationLabel: 'Front 2nd',
      borrowerName: 'Mark', borrowerIsYou: true, lentDate: null, returnedDate: null, neededBy: null, dueDate: null,
      daysOverdue: null, daysOut: null, owner: { profileId: 'craig', name: 'Craig' },
    }],
    trips: [],
    reviews: [{ ...review, assignedTo: 'mark', status: 'answered' }],
  })
  show()
  const all = await screen.findByRole('region', { name: 'Everything waiting' })
  const yours = await within(all).findByRole('heading', { name: 'Yours' })
  const others = within(all).getByRole('heading', { name: 'Waiting on others' })
  const put = within(all).getByText(/Put back Halloween/)
  const thing = within(all).getByText(/Craig to hand over The Thing/)
  const answered = within(all).getByText('You answered · waiting for the admin')
  const after = (a: Node, b: Node) => Boolean(a.compareDocumentPosition(b) & Node.DOCUMENT_POSITION_FOLLOWING)
  expect(after(yours, put) && after(put, others)).toBe(true)
  expect(after(others, thing) && after(others, answered)).toBe(true)
})

it('lists somebody else’s phone under Waiting on others, labelled with them (AQ3, #446)', async () => {
  auth.role = 'admin'
  const scott = '3f2504e0-4f89-41d3-9a0c-0305e82c3611'
  api.fetchAttention.mockResolvedValue({
    checkedAt: null,
    items: [
      { key: `person:${scott}:notifications`, message: 'Scott has no phone getting notifications.', since: '2026-12-20T08:00:00Z', noteId: null, fromProfileId: null, fromName: null, body: null, aboutProfileId: scott, aboutName: 'Scott' },
      { key: 'identify:year-doubt', message: '2 identified films have a disc page or review for another year.', since: null, noteId: null, fromProfileId: null, fromName: null, body: null },
    ],
  })
  show()
  const all = await screen.findByRole('region', { name: 'Everything waiting' })
  const others = await within(all).findByRole('heading', { name: 'Waiting on others' })
  const phone = await within(all).findByText('Scott has no phone getting notifications.')
  const doubt = within(all).getByText(/2 identified films/)
  const after = (a: Node, b: Node) => Boolean(a.compareDocumentPosition(b) & Node.DOCUMENT_POSITION_FOLLOWING)
  expect(after(doubt, others) && after(others, phone)).toBe(true)
  expect(within(all).getByRole('link', { name: 'Scott’s: open their page' }).getAttribute('href')).toBe(`/people/${scott}`)
})

it('says nothing is waiting on you, and still lists what waits on others', async () => {
  api.fetchNeedsYou.mockResolvedValue({
    items: [{
      kind: 'handOver', loanId: 'loan-1', movieId: 'film-1', movieTitle: 'The Thing', posterPath: null, locationLabel: 'Front 2nd',
      borrowerName: 'Mark', borrowerIsYou: true, lentDate: null, returnedDate: null, neededBy: null, dueDate: null,
      daysOverdue: null, daysOut: null, owner: { profileId: 'craig', name: 'Craig' },
    }],
    trips: [],
    reviews: [],
  })
  show()
  const all = await screen.findByRole('region', { name: 'Everything waiting' })
  expect(await within(all).findByText('Nothing is waiting on you.')).toBeTruthy()
  expect(within(all).getByRole('heading', { name: 'Waiting on others' })).toBeTruthy()
  expect(within(all).getByText(/Craig to hand over The Thing/)).toBeTruthy()
})

it('asks whether you watched a settled film, as Home does, and keeps what you said until you leave (AL5, #422)', async () => {
  const film = { suggestionId: 's', movieId: 'm', title: '1917', posterPath: null }
  api.fetchNeedsYou.mockResolvedValue({ items: [], trips: [], reviews: [], didYouWatch: [{ sessionId: 'n1', movieId: 'm', title: '1917', posterPath: null, day: '2026-01-02', plannedStart: null, withNames: ['Craig'], watchedNames: [], justYou: false, choices: [] }] })
  nights.sayWatched.mockImplementation(() => {
    api.fetchNeedsYou.mockResolvedValue({ items: [], trips: [], reviews: [], didYouWatch: [] })
    return Promise.resolve({
      id: 'n1', plannedStart: null, people: [{ id: 'craig', displayName: 'Craig', isIn: true }, { id: 'mark', displayName: 'Mark', isIn: true }], match: film, settled: { film },
      watched: { day: '2026-01-02', asked: false, justYou: false, you: true, canUndo: true, by: [{ id: 'mark', displayName: 'Mark' }, { id: 'craig', displayName: 'Craig' }], viewing: { id: 'v', rating: null } },
    })
  })
  show(createQueryClient())
  expect(await screen.findByText(/^Did you watch 1917 on Fri 2 Jan/)).toBeTruthy()
  fireEvent.click(screen.getByRole('button', { name: 'Yes, log it for us both' }))
  expect(await screen.findByText('Logged for you and Craig')).toBeTruthy()
  await vi.waitFor(() => expect(api.fetchNeedsYou.mock.calls.length).toBeGreaterThan(1))
  expect(screen.getByRole('group', { name: 'Your rating for 1917' })).toBeTruthy()
})

describe('AG11 (#390): a want’s question clears once the want is the film its answer names', () => {
  const want: AssignedReview = {
    ...review, kind: 'wanted_identity', title: "Check Dead Man's Shoes on Wanted",
    question: "Is the wanted film Dead Man's Shoes (2004) or Dead Man's Shoes (1940)?",
    choices: [{ value: '2004', label: "Dead Man's Shoes (2004)" }, { value: '1940', label: "Dead Man's Shoes (1940)" }, { value: 'unsure', label: 'Not sure yet' }],
    revision: 2, answer: '1940', status: 'resolved', canAnswer: false,
  }

  it('says it is resolved without claiming any catalogue work, for either person', async () => {
    for (const role of ['admin', 'viewer']) {
      auth.role = role
      api.fetchAssignedReviews.mockResolvedValue([want])
      api.fetchNeedsYou.mockResolvedValue({ items: [], trips: [], reviews: [] })
      show()
      const card = await screen.findByRole('region', { name: "Check Dead Man's Shoes on Wanted" })
      expect(within(card).getByText('For Mark · Resolved — the want is the film the answer names')).not.toBeNull()
      expect(within(card).queryByText(/through the catalogue|awaiting correction/)).toBeNull()
      expect(within(card).getByText("Recorded answer: Dead Man's Shoes (1940)")).not.toBeNull()
      expect(within(card).queryByRole('radio')).toBeNull()
      cleanup()
    }
  })

  it('keeps the catalogue wording for the other questions it is true of', async () => {
    api.fetchAssignedReviews.mockResolvedValue([{ ...review, status: 'resolved', canAnswer: false }])
    show()
    expect(await screen.findByText('For Mark · Resolved through the catalogue')).not.toBeNull()
  })
})

describe('AQ4 (#447): every finished question folds away, not only diary ones', () => {
  const settled = { ...review, id: '322f1f64-9efc-42af-abc2-7565b7907c22', status: 'resolved' as const, canAnswer: false }
  const closedOne = {
    ...review, id: '322f1f64-9efc-42af-abc2-7565b7907c23', title: "Check Heat's DVD", status: 'closed' as const,
    answer: '1953' as const, canAnswer: false, closedAt: '2026-11-25T12:07:27Z', closedByName: 'Craig', canReopen: true,
  }
  const open = { ...review, id: '322f1f64-9efc-42af-abc2-7565b7907c24', title: "Check Alien's Blu-ray" }

  it('folds a resolved and a closed question, and leaves an open one at the top', async () => {
    api.fetchAssignedReviews.mockResolvedValue([settled, closedOne, open])
    show()
    const asked = await screen.findByRole('region', { name: "Check Alien's Blu-ray" })
    const fold = screen.getByText('Questions done (2)').closest('details') as HTMLDetailsElement
    expect(fold.open).toBe(false)
    expect(fold.contains(asked)).toBe(false)
    expect(within(fold).getByRole('region', { name: "Check Titanic's Blu-ray", hidden: true })).toBeTruthy()
    expect(within(fold).getByText('For Mark · Resolved through the catalogue')).toBeTruthy()
    expect(within(fold).getByRole('region', { name: "Check Heat's DVD", hidden: true })).toBeTruthy()
  })

  it('opens the fold when a link names a finished question', async () => {
    api.fetchAssignedReviews.mockResolvedValue([settled, open])
    const client = new QueryClient({ defaultOptions: { queries: { retry: false }, mutations: { retry: false } } })
    render(<QueryClientProvider client={client}><MemoryRouter initialEntries={[`/needs-you?review=${settled.id}`]}><AssignedReviewsPage /></MemoryRouter></QueryClientProvider>)
    await screen.findByRole('region', { name: "Check Alien's Blu-ray" })
    const fold = screen.getByText('Questions done (1)').closest('details') as HTMLDetailsElement
    expect(fold.open).toBe(true)
  })
})

describe('AH2 (#401): the admin closes a question', () => {
  const answered = { ...review, status: 'answered' as const, answer: '1953' as const, answeredAt: '2026-11-15T20:57:27Z', canAnswer: false, revision: 2 }
  const closed = { ...answered, status: 'closed' as const, revision: 3, closedAt: '2026-11-25T12:07:27Z', closedByName: 'Craig', canReopen: true }

  it('offers the admin Close on an answered question, and closes it at the revision shown', async () => {
    auth.role = 'admin'
    api.fetchAssignedReviews.mockResolvedValue([{ ...answered, canClose: true }])
    api.closeReview.mockResolvedValue(closed)
    show()
    const card = await screen.findByRole('region', { name: "Check Titanic's Blu-ray" })
    fireEvent.click(within(card).getByRole('button', { name: 'Close this question' }))
    await vi.waitFor(() => expect(api.closeReview).toHaveBeenCalledWith(review.id, 2))
    expect(api.fetchAssignedReviews).toHaveBeenCalledWith(true)
  })

  it('says who closed it and when, and offers Reopen', async () => {
    auth.role = 'admin'
    api.fetchAssignedReviews.mockResolvedValue([closed])
    api.reopenReview.mockResolvedValue({ ...answered, revision: 4 })
    show()
    const card = await screen.findByRole('region', { name: "Check Titanic's Blu-ray" })
    expect(within(card).getByText('For Mark · Closed by Craig · 25 Nov')).not.toBeNull()
    expect(within(card).queryByRole('button', { name: 'Close this question' })).toBeNull()
    fireEvent.click(within(card).getByRole('button', { name: 'Reopen' }))
    await vi.waitFor(() => expect(api.reopenReview).toHaveBeenCalledWith(review.id, 3))
  })

  it('offers the person it is for neither control', async () => {
    api.fetchAssignedReviews.mockResolvedValue([answered, { ...closed, id: '0b6ccc42-9b9c-4e85-8d81-f476772e9971', canReopen: false }])
    show()
    await screen.findAllByRole('region', { name: "Check Titanic's Blu-ray" })
    expect(screen.queryByRole('button', { name: 'Close this question' })).toBeNull()
    expect(screen.queryByRole('button', { name: 'Reopen' })).toBeNull()
    expect(screen.getByText('For Mark · Closed by Craig · 25 Nov')).not.toBeNull()
  })
})

describe('AI3 (#406): a doubtful diary line is one tap for its own person', () => {
  const entry: AssignedReview = {
    ...review, id: '0b6ccc42-9b9c-4e85-8d81-f476772e9406', kind: 'diary_entry', movieId: null,
    title: 'Quill (2005) in your diary', question: 'Which film did you log on 3 Mar 2024 (rated 3.5, a rewatch)?',
    evidence: 'More than one film has this name, so the diary import left this watch out.',
    choices: [
      { value: 'film1', label: 'Quill (2005), Ada Lane' }, { value: 'film2', label: 'Quill (2005), Bo Reed' },
      { value: 'none', label: 'None of these' }, { value: 'unsure', label: 'Not sure yet' },
    ],
  }
  const recorded = { ...entry, revision: 2, answer: 'film1' as const, status: 'resolved' as const, canAnswer: false }

  it('records the watch with one tap on a film, with no Save step and no catalogue link', async () => {
    api.fetchAssignedReviews.mockResolvedValue([entry])
    api.answerReview.mockResolvedValue(recorded)
    show()
    const card = await screen.findByRole('region', { name: 'Quill (2005) in your diary' })
    expect(within(card).getByText('For Mark · Needs your answer')).not.toBeNull()
    const answer = within(card).getByRole('group', { name: 'Your answer' })
    expect(within(answer).getAllByRole('button').map(button => button.textContent)).toEqual([
      'Quill (2005), Ada Lane', 'Quill (2005), Bo Reed', 'None of these', 'Not sure yet',
    ])
    expect(within(card).queryByRole('link')).toBeNull()
    expect(within(card).queryByText(/no longer available/)).toBeNull()
    expect(within(card).queryByRole('button', { name: 'Save observation' })).toBeNull()
    api.fetchAssignedReviews.mockResolvedValue([recorded])
    fireEvent.click(within(answer).getByRole('button', { name: 'Quill (2005), Ada Lane' }))
    await vi.waitFor(() => expect(api.answerReview).toHaveBeenCalledWith(entry.id, 1, 'film1'))
    expect(api.answerReview).toHaveBeenCalledTimes(1)
    // It stays in place, saying what the tap did.
    const done = await screen.findByText('For Mark · Done — the watch is recorded')
    expect(done).not.toBeNull()
    expect(screen.getByText('Recorded answer: Quill (2005), Ada Lane')).not.toBeNull()
    expect(screen.queryByRole('group', { name: 'Your answer' })).toBeNull()
  })

  it('says what a correction and None of these did, and folds the ones done before the page opened', async () => {
    const moved = {
      ...recorded, id: '0b6ccc42-9b9c-4e85-8d81-f476772e9407', kind: 'diary_correction' as const,
      title: 'Carrie (2013) in your diary', movieId: '8e25a5a4-ffcd-496d-aefc-d3cc9a5d8d67',
    }
    const none = { ...recorded, id: '0b6ccc42-9b9c-4e85-8d81-f476772e9408', title: 'Lark (2010) in your diary', answer: 'none' as const }
    api.fetchAssignedReviews.mockResolvedValue([entry, moved, none])
    show()
    await screen.findByRole('region', { name: 'Quill (2005) in your diary' })
    // AQ4 (#447): the fold holds every finished question now, so it is no longer only the diary's.
    const fold = screen.getByText('Questions done (2)').closest('details')
    expect(fold).not.toBeNull()
    const correction = within(fold as HTMLElement).getByRole('region', { name: 'Carrie (2013) in your diary', hidden: true })
    expect(within(correction).getByText('For Mark · Done — the watch moved')).not.toBeNull()
    expect(within(correction).getByRole('link', { name: 'Open the film it is recorded on', hidden: true }).getAttribute('href'))
      .toBe(`/movies/${moved.movieId}`)
    expect(within(fold as HTMLElement).getByText('For Mark · Done — nothing recorded')).not.toBeNull()
  })
})

it('lets a movie night be turned down from here too, with the way to take it back (AL4, #422)', async () => {
  const invite = { sessionId: 'n1', fromName: 'Craig', withNames: [], films: 10, posters: [], plannedStart: null, createdAt: new Date().toISOString(), settledOn: null }
  api.fetchNeedsYou.mockResolvedValue({ items: [], trips: [], reviews: [], nightInvites: [invite] })
  nights.sayCantMakeIt.mockImplementation(() => {
    api.fetchNeedsYou.mockResolvedValue({ items: [], trips: [], reviews: [], nightInvites: [] })
    return Promise.resolve({ id: 'n1' })
  })
  show(createQueryClient())
  fireEvent.click(await screen.findByRole('button', { name: 'Can’t make it' }))

  expect(await screen.findByText('Craig can see you can’t make it tonight.')).not.toBeNull()
  await vi.waitFor(() => expect(api.fetchNeedsYou.mock.calls.length).toBeGreaterThan(1))
  expect(screen.getByRole('button', { name: 'Undo' })).not.toBeNull()
  expect(screen.queryByText('Nothing is waiting on you.')).toBeNull()
})
