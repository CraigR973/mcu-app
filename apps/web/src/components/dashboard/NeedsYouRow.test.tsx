// @vitest-environment happy-dom
import { onlineManager, QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { cleanup, fireEvent, render, screen, within } from '@testing-library/react'
import { MemoryRouter } from 'react-router'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import type { NeedsYouItem } from '@mcu/shared'

const auth = vi.hoisted(() => ({ signedIn: true, craig: false }))
vi.mock('@/context/auth', () => ({
  useAuth: () => ({
    profile: !auth.signedIn
      ? null
      : auth.craig
        ? { id: 'p-craig', displayName: 'Craig', role: 'admin', hasPin: true, onboardingCompleted: true }
        : { id: 'p-mark', displayName: 'Mark', role: 'viewer', hasPin: true, onboardingCompleted: true },
  }),
}))

const api = vi.hoisted(() => ({ fetchNeedsYou: vi.fn(), fetchAttention: vi.fn(), clearCraigNote: vi.fn() }))
vi.mock('@/lib/api', async (importOriginal) => ({
  ...(await importOriginal<typeof import('@/lib/api')>()),
  ...api,
}))

const nights = vi.hoisted(() => ({ fetchMovieNight: vi.fn(), rateViewing: vi.fn(), sayCantMakeIt: vi.fn(), sayWatched: vi.fn(), sayTripWatched: vi.fn() }))
vi.mock('@/lib/movie-night-api', () => nights)

import { needsYouCopy } from '@/lib/needs-you'
import { createQueryClient } from '@/lib/query-client'
import { londonDate } from '@/lib/utils'

import { tripFixture } from '@/pages/cinema-trip-fixture'

import { NeedsYouRow } from './NeedsYouRow'

const BASE: NeedsYouItem = {
  kind: 'putBack',
  loanId: '3f2504e0-4f89-41d3-9a0c-0305e82c3201',
  movieId: '3f2504e0-4f89-41d3-9a0c-0305e82c3301',
  movieTitle: 'Pulp Fiction',
  posterPath: null,
  locationLabel: 'Front 2nd',
  borrowerName: 'Craig',
  borrowerIsYou: false,
  lentDate: '2026-10-21',
  returnedDate: '2026-10-28',
  neededBy: null,
  dueDate: null,
  daysOverdue: null,
  daysOut: null,
  owner: null,
}

function item(overrides: Partial<NeedsYouItem>): NeedsYouItem {
  return { ...BASE, ...overrides } as NeedsYouItem
}

function renderRow(client = new QueryClient({ defaultOptions: { queries: { retry: false } } })) {
  render(
    <QueryClientProvider client={client}>
      <MemoryRouter>
        <NeedsYouRow />
      </MemoryRouter>
    </QueryClientProvider>,
  )
}

beforeEach(() => {
  auth.signedIn = true
  auth.craig = false
  api.fetchNeedsYou.mockResolvedValue({ items: [] })
  api.fetchAttention.mockResolvedValue({ items: [], checkedAt: null })
  api.clearCraigNote.mockResolvedValue(undefined)
})

afterEach(() => {
  cleanup()
  vi.clearAllMocks()
})

describe('needsYouCopy', () => {
  it('names the film, the action and where the disc goes', () => {
    expect(needsYouCopy(BASE)).toEqual({
      title: 'Put back Pulp Fiction',
      detail: 'Returned 28 Oct · goes to Front 2nd',
      to: `/loans?view=back&loan=${BASE.loanId}`,
    })
    expect(needsYouCopy(item({ locationLabel: 'Unfiled' })).detail).toBe('Returned 28 Oct · choose a shelf')
  })

  it('asks the shelf keeper to hand over a requested disc', () => {
    expect(needsYouCopy(item({ kind: 'handOver', borrowerName: 'Craig', lentDate: null, returnedDate: null, neededBy: '2026-11-06' }))).toEqual({
      title: 'Hand over Pulp Fiction',
      detail: 'Craig asked for it · needed by 6 Nov',
      to: `/loans?view=open&loan=${BASE.loanId}`,
    })
  })

  it('words an overdue loan for its borrower and for everyone else', () => {
    const late = item({ kind: 'overdue', lentDate: '2026-10-18', returnedDate: null, dueDate: '2026-11-01', daysOverdue: 3, daysOut: 17 })
    expect(needsYouCopy({ ...late, borrowerIsYou: true })).toMatchObject({
      title: 'Give back Pulp Fiction',
      detail: "You've had it since 18 Oct · 3 days overdue",
    })
    expect(needsYouCopy(late)).toMatchObject({
      title: 'Ask Craig for Pulp Fiction',
      detail: 'Lent 18 Oct · 3 days overdue',
      to: `/loans?view=open&loan=${BASE.loanId}`,
    })
    const open = item({ kind: 'overdue', lentDate: '2026-10-18', returnedDate: null, daysOut: 1 })
    expect(needsYouCopy(open).detail).toBe('Lent 18 Oct · out 1 day, no due date')
  })
})

describe('NeedsYouRow', () => {
  it('is hidden when nothing needs the person', async () => {
    renderRow()
    await vi.waitFor(() => expect(api.fetchNeedsYou).toHaveBeenCalled())
    expect(screen.queryByRole('region', { name: /Needs you/ })).toBeNull()
  })

  it('lists each job as a link to the exact place, most pressing first as the API orders them', async () => {
    api.fetchNeedsYou.mockResolvedValue({
      items: [
        item({ kind: 'overdue', movieTitle: 'Halloween', loanId: '3f2504e0-4f89-41d3-9a0c-0305e82c3202', lentDate: '2026-10-18', returnedDate: null, daysOut: 17 }),
        BASE,
      ],
    })
    renderRow()
    const row = await screen.findByRole('region', { name: /Needs you/ })
    // AE9: each row's own link comes first; its label is a link to whose it is.
    const links = within(row).getAllByRole('listitem').map((li) => within(li).getAllByRole('link')[0])
    expect(links.map((link) => link.getAttribute('href'))).toEqual([
      '/loans?view=open&loan=3f2504e0-4f89-41d3-9a0c-0305e82c3202',
      `/loans?view=back&loan=${BASE.loanId}`,
    ])
    expect(links[0].textContent).toContain('Ask Craig for Halloween')
    expect(links[0].textContent).toContain('Lent 18 Oct · out 17 days, no due date')
    expect(links[1].textContent).toContain('Put back Pulp Fiction')
  })

  it('shows five and points at Needs you for every one (AE8)', async () => {
    api.fetchNeedsYou.mockResolvedValue({
      items: Array.from({ length: 7 }, (_, index) => item({ movieTitle: `Film ${String(index)}`, loanId: `3f2504e0-4f89-41d3-9a0c-0305e82c32${String(10 + index)}` })),
    })
    renderRow()
    const row = await screen.findByRole('region', { name: /Needs you/ })
    expect(within(row).getAllByRole('listitem')).toHaveLength(5)
    expect(within(row).getByRole('link', { name: 'See all 7 on Needs you' }).getAttribute('href')).toBe('/needs-you')
  })

  it('asks you to a movie night, first, with the way in (AL3, #422)', async () => {
    api.fetchNeedsYou.mockResolvedValue({
      items: [BASE],
      nightInvites: [{ sessionId: 'n1', fromName: 'Craig', withNames: ['Sam'], films: 13, posters: ['/a.jpg', '/b.jpg', '/c.jpg'], plannedStart: null, createdAt: new Date().toISOString() }],
    })
    renderRow()
    const row = await screen.findByRole('region', { name: /Needs you/ })
    const [invite, disc] = within(row).getAllByRole('listitem')
    expect(within(invite).getByText('Craig asked you to a movie night')).toBeTruthy()
    expect(within(invite).getByText('Tonight, with Sam. 13 films to pick from.')).toBeTruthy()
    expect(within(invite).getByRole('link', { name: 'Pick films' }).getAttribute('href')).toBe('/movie-night/n1')
    // The posters are decoration: nothing for a screen reader to read three times over.
    expect(within(invite).queryAllByRole('img')).toEqual([])
    expect(invite.querySelectorAll('img')).toHaveLength(3)
    expect(disc.textContent).toContain('Put back Pulp Fiction')
  })

  describe('saying no to a movie night from Home (AL4, #422)', () => {
    const asked = (changes: object = {}) => ({ sessionId: 'n1', fromName: 'Craig', withNames: ['Sam'], films: 13, posters: [], plannedStart: null, createdAt: new Date().toISOString(), settledOn: null, ...changes })
    const cantMakeIt = () => screen.findByRole('button', { name: 'Can’t make it' })

    it('says who can see it and can be taken back, though the API has let the invitation go', async () => {
      api.fetchNeedsYou.mockResolvedValue({ items: [], nightInvites: [asked()] })
      nights.sayCantMakeIt.mockImplementation((_, cant: boolean) => {
        api.fetchNeedsYou.mockResolvedValue({ items: [], nightInvites: cant ? [] : [asked()] })
        return Promise.resolve({ id: 'n1' })
      })
      // The app's own client: every change makes Home ask again what needs you.
      renderRow(createQueryClient())
      fireEvent.click(await cantMakeIt())

      expect(await screen.findByText('Craig can see you can’t make it tonight.')).toBeTruthy()
      expect(nights.sayCantMakeIt).toHaveBeenLastCalledWith('n1', true)
      await vi.waitFor(() => expect(api.fetchNeedsYou.mock.calls.length).toBeGreaterThan(1))
      const undo = screen.getByRole('button', { name: 'Undo' })
      expect(document.activeElement).toBe(undo)
      expect(screen.queryByRole('link', { name: 'Pick films' })).toBeNull()
      // It is in the list, and no longer needs them.
      expect(screen.getByRole('heading', { name: 'Needs you' }).textContent).toBe('Needs you')

      fireEvent.click(undo)
      expect(await screen.findByRole('link', { name: 'Pick films' })).toBeTruthy()
      expect(nights.sayCantMakeIt).toHaveBeenLastCalledWith('n1', false)
      expect(screen.getByRole('heading', { name: 'Needs you' }).textContent).toBe('Needs you1')
    })

    it('keeps the order of two, so the other does not move under a finger', async () => {
      const later = asked({ sessionId: 'n2', fromName: 'Sam', withNames: [], plannedStart: '2027-01-09T20:00:00Z' })
      api.fetchNeedsYou.mockResolvedValue({ items: [], nightInvites: [asked(), later] })
      nights.sayCantMakeIt.mockImplementation(() => {
        api.fetchNeedsYou.mockResolvedValue({ items: [], nightInvites: [asked()] })
        return Promise.resolve({ id: 'n2' })
      })
      renderRow(createQueryClient())
      fireEvent.click((await screen.findAllByRole('button', { name: 'Can’t make it' }))[1])

      expect(await screen.findByText(/^Sam can see you can’t make it on Sat 9 Jan/)).toBeTruthy()
      const [first, second] = screen.getAllByRole('listitem')
      expect(within(first).getByText('Craig asked you to a movie night')).toBeTruthy()
      expect(within(second).getByRole('button', { name: 'Undo' })).toBeTruthy()
    })

    it('says why it was not saved, and leaves the invitation as it was', async () => {
      api.fetchNeedsYou.mockResolvedValue({ items: [], nightInvites: [asked()] })
      nights.sayCantMakeIt.mockRejectedValue(new Error('That movie night has ended'))
      renderRow()
      fireEvent.click(await cantMakeIt())
      expect((await screen.findByRole('alert')).textContent).toBe('That movie night has ended')
      expect(screen.getByRole('link', { name: 'Pick films' })).toBeTruthy()
    })

    it('opens a night whose film is settled on the film, not on picking', async () => {
      api.fetchNeedsYou.mockResolvedValue({ items: [], nightInvites: [asked({ settledOn: 'Heat' })] })
      renderRow()
      expect(await screen.findByText('Tonight, with Sam. The film is Heat.')).toBeTruthy()
      expect(screen.getByRole('link', { name: 'See the film' }).getAttribute('href')).toBe('/movie-night/n1')
    })
  })

  describe('"Did you watch it?", the morning after (AL5, #422)', () => {
    const YESTERDAY = new Date(Date.parse(londonDate()) - 86_400_000).toISOString().slice(0, 10)
    const ask = (sessionId: string, title: string, changes: object = {}) => ({
      sessionId, movieId: 'm', title, posterPath: null, day: YESTERDAY, plannedStart: null, withNames: ['Craig'], watchedNames: [], justYou: false, choices: [], ...changes,
    })
    const MARK = { id: 'p-mark', displayName: 'Mark' }
    const CRAIG = { id: 'p-craig', displayName: 'Craig' }
    /** The night as an answer leaves it. */
    const answered = (sessionId: string, title: string, watched: object) => {
      const film = { suggestionId: 's', movieId: 'm', title, posterPath: null }
      return {
        id: sessionId, plannedStart: null, people: [{ ...CRAIG, isIn: true }, { ...MARK, isIn: true }], match: film, settled: { film },
        watched: { day: YESTERDAY, asked: false, justYou: false, you: true, canUndo: true, by: [CRAIG, MARK], viewing: { id: 'v', rating: null }, choices: [], byRule: false, ...watched },
      }
    }
    const heading = () => screen.getByRole('heading', { name: 'Needs you' }).textContent

    it('asks once, logs it on one tap, and keeps the stars there though the API has let the question go', async () => {
      api.fetchNeedsYou.mockResolvedValue({ items: [], didYouWatch: [ask('n1', '1917')] })
      nights.sayWatched.mockImplementation(() => {
        api.fetchNeedsYou.mockResolvedValue({ items: [], didYouWatch: [] })
        return Promise.resolve(answered('n1', '1917', {}))
      })
      nights.rateViewing.mockResolvedValue({ personalRating: 5 })
      // The app's own client, which reads Needs you again after every change.
      renderRow(createQueryClient())
      expect(await screen.findByText('Did you watch 1917 last night?')).toBeTruthy()
      expect(heading()).toBe('Needs you1')
      fireEvent.click(screen.getByRole('button', { name: 'Yes, log it for us both' }))

      const status = await screen.findByText('Logged for you and Craig')
      expect(nights.sayWatched).toHaveBeenCalledWith('n1', true, true, null)
      await vi.waitFor(() => expect(api.fetchNeedsYou.mock.calls.length).toBeGreaterThan(1))
      expect(document.activeElement).toBe(status)
      expect(screen.queryByText(/Did you watch/)).toBeNull()
      expect(heading()).toBe('Needs you')
      expect(screen.getByText('What did you think of 1917?')).toBeTruthy()
      fireEvent.click(screen.getByRole('button', { name: '5 stars' }))
      await vi.waitFor(() => expect(nights.rateViewing).toHaveBeenCalledWith('v', 5))
    })

    it('takes an answer back, and is asked again', async () => {
      api.fetchNeedsYou.mockResolvedValue({ items: [], didYouWatch: [ask('n1', '1917')] })
      nights.sayWatched
        .mockResolvedValueOnce(answered('n1', '1917', { you: false, by: [], viewing: null }))
        .mockResolvedValueOnce(answered('n1', '1917', { asked: true, you: null, canUndo: false, by: [], viewing: null }))
      renderRow()
      fireEvent.click(await screen.findByRole('button', { name: 'We didn’t' }))
      expect(await screen.findByText('No problem. 1917 is back on the list for next time.')).toBeTruthy()
      fireEvent.click(screen.getByRole('button', { name: 'Undo' }))
      expect(await screen.findByText('Did you watch 1917 last night?')).toBeTruthy()
      // Undo has gone, and the question is in its place.
      expect(document.activeElement?.textContent).toBe('Yes, log it for us both')
      expect(nights.sayWatched).toHaveBeenLastCalledWith('n1', null, true, null)
      expect(heading()).toBe('Needs you1')
    })

    it('keeps the order of two, so the other does not move under a finger', async () => {
      const older = ask('n2', 'Heat', { day: '2026-01-02' })
      api.fetchNeedsYou.mockResolvedValue({ items: [], didYouWatch: [ask('n1', '1917'), older] })
      nights.sayWatched.mockImplementation(() => {
        api.fetchNeedsYou.mockResolvedValue({ items: [], didYouWatch: [older] })
        return Promise.resolve(answered('n1', '1917', {}))
      })
      renderRow(createQueryClient())
      fireEvent.click((await screen.findAllByRole('button', { name: 'Yes, log it for us both' }))[0])
      expect(await screen.findByText('Logged for you and Craig')).toBeTruthy()
      await vi.waitFor(() => expect(api.fetchNeedsYou.mock.calls.length).toBeGreaterThan(1))
      const [first, second] = screen.getAllByRole('listitem')
      expect(within(first).getByText('Logged for you and Craig')).toBeTruthy()
      expect(within(second).getByText(/^Did you watch Heat on Fri 2 Jan/)).toBeTruthy()
    })

    describe('a night nobody settled (AO1, #434)', () => {
      const HEAT = { suggestionId: 's-heat', movieId: null, title: 'Heat', posterPath: null }
      const ALIEN = { suggestionId: 's-alien', movieId: null, title: 'Alien', posterPath: null }
      const which = () => ask('n9', 'Heat or Alien', { movieId: null, choices: [HEAT, ALIEN] })

      it('asks which film, then asks about the one tapped, and says which', async () => {
        api.fetchNeedsYou.mockResolvedValue({ items: [], didYouWatch: [which()] })
        nights.sayWatched.mockResolvedValue({ ...answered('n9', 'Alien', {}), settled: { film: { ...ALIEN, movieId: 'm' } }, match: { ...ALIEN, movieId: 'm' } })
        renderRow()
        expect(await screen.findByText('Did you watch one of these last night?')).toBeTruthy()
        expect(screen.getByText('With Craig')).toBeTruthy()
        fireEvent.click(screen.getByRole('button', { name: 'Alien' }))
        expect(screen.getByText('You watched Alien')).toBeTruthy()
        expect(nights.sayWatched).not.toHaveBeenCalled()
        // Back to the films, and on again.
        fireEvent.click(screen.getByRole('button', { name: 'Back' }))
        fireEvent.click(screen.getByRole('button', { name: 'Alien' }))
        fireEvent.click(screen.getByRole('button', { name: 'Yes, log it for us both' }))

        expect(await screen.findByText('Logged for you and Craig')).toBeTruthy()
        expect(nights.sayWatched).toHaveBeenCalledWith('n9', true, true, 's-alien')
      })

      it('says none of these for everyone, and takes it back', async () => {
        api.fetchNeedsYou.mockResolvedValue({ items: [], didYouWatch: [which()] })
        const unsettled = (watched: object) => ({
          ...answered('n9', 'Heat', {}), match: null, settled: null,
          watched: { day: YESTERDAY, asked: false, justYou: false, you: false, canUndo: true, by: [], viewing: null, choices: [HEAT, ALIEN], byRule: false, ...watched },
        })
        nights.sayWatched
          .mockResolvedValueOnce(unsettled({}))
          .mockResolvedValueOnce(unsettled({ asked: true, you: null, canUndo: false }))
        renderRow()
        fireEvent.click(await screen.findByRole('button', { name: 'None of these' }))

        expect(await screen.findByText('You didn’t watch any of them.')).toBeTruthy()
        expect(nights.sayWatched).toHaveBeenCalledWith('n9', false, true, null)
        fireEvent.click(screen.getByRole('button', { name: 'Undo' }))
        expect(await screen.findByRole('button', { name: 'Heat' })).toBeTruthy()
        expect(nights.sayWatched).toHaveBeenLastCalledWith('n9', null, true, null)
      })

      it('asks about a lone film as any night is, and names it', async () => {
        api.fetchNeedsYou.mockResolvedValue({ items: [], didYouWatch: [ask('n9', 'Heat', { movieId: null, choices: [HEAT] })] })
        nights.sayWatched.mockResolvedValue(answered('n9', 'Heat', {}))
        renderRow()
        fireEvent.click(await screen.findByRole('button', { name: 'Yes, log it for us both' }))

        expect(await screen.findByText('Logged for you and Craig')).toBeTruthy()
        expect(nights.sayWatched).toHaveBeenCalledWith('n9', true, true, 's-heat')
      })
    })

    describe('after a cinema trip (AN2, #430)', () => {
      const tripAsk = {
        tripId: 't1', movieId: null, title: 'Wild Horse Nine', posterPath: null, day: YESTERDAY,
        plannedStart: `${YESTERDAY}T20:10:00Z`, venueName: 'ODEON Glasgow Quay', withNames: ['Craig'], watchedNames: [], justYou: false, choices: [],
      }
      /** The trip as an answer leaves it: Craig's, with Mark going. */
      const tripAnswered = (watched: object) => tripFixture({
        id: 't1', filmTitle: 'Wild Horse Nine', status: 'past',
        proposer: { profileId: 'p-craig', displayName: 'Craig', isYou: false },
        invitees: [{ profileId: 'p-mark', displayName: 'Mark', isYou: true, reply: 'going', replyRevision: 1, repliedAtUtc: null, suggestion: null, told: null }],
        watched: { day: YESTERDAY, asked: false, justYou: false, you: true, canUndo: true, by: [CRAIG, MARK], viewing: { id: 'v', rating: null }, choices: [], byRule: false, ...watched },
      })

      it('asks in the same list as a night, in the same words, and answers the trip', async () => {
        api.fetchNeedsYou.mockResolvedValue({ items: [], didYouWatch: [ask('n1', '1917', { day: '2026-01-02' })], tripDidYouWatch: [tripAsk] })
        nights.sayTripWatched.mockResolvedValue(tripAnswered({}))
        renderRow()
        expect(await screen.findByText('Did you watch Wild Horse Nine last night?')).toBeTruthy()
        expect(heading()).toBe('Needs you2')
        // The latest first: the trip, then the older night.
        const [trip, night] = screen.getAllByRole('listitem')
        expect(within(night).getByText(/^Did you watch 1917 on Fri 2 Jan/)).toBeTruthy()
        fireEvent.click(within(trip).getByRole('button', { name: 'Yes, log it for us both' }))
        expect(await screen.findByText('You and Craig saw it')).toBeTruthy()
        expect(nights.sayTripWatched).toHaveBeenCalledWith('t1', true, true)
        expect(nights.sayWatched).not.toHaveBeenCalled()
        expect(heading()).toBe('Needs you1')
      })

      it('takes it back, with no night\'s list to go back on', async () => {
        api.fetchNeedsYou.mockResolvedValue({ items: [], tripDidYouWatch: [tripAsk] })
        nights.sayTripWatched
          .mockResolvedValueOnce(tripAnswered({ you: false, by: [], viewing: null }))
          .mockResolvedValueOnce(tripAnswered({ asked: true, you: null, canUndo: false, by: [], viewing: null }))
        renderRow()
        fireEvent.click(await screen.findByRole('button', { name: 'We didn’t' }))
        expect(await screen.findByText('You didn’t watch it.')).toBeTruthy()
        expect(screen.queryByText(/back on the list/)).toBeNull()
        fireEvent.click(screen.getByRole('button', { name: 'Undo' }))
        expect(await screen.findByText('Did you watch Wild Horse Nine last night?')).toBeTruthy()
        expect(nights.sayTripWatched).toHaveBeenLastCalledWith('t1', null, true)
      })
    })

    it('says why it was not saved, and asks still', async () => {
      api.fetchNeedsYou.mockResolvedValue({ items: [], didYouWatch: [ask('n1', '1917')] })
      nights.sayWatched.mockRejectedValue(new Error('That film is in the Trash'))
      renderRow()
      fireEvent.click(await screen.findByRole('button', { name: 'Just me' }))
      expect((await screen.findByRole('alert')).textContent).toBe('That film is in the Trash')
      expect(nights.sayWatched).toHaveBeenCalledWith('n1', true, false, null)
      expect(screen.getByText('Did you watch 1917 last night?')).toBeTruthy()
      expect(nights.fetchMovieNight).not.toHaveBeenCalled()
    })
  })

  it('keeps a night in progress in reach once you have opened it, above what is next (AL3)', async () => {
    api.fetchNeedsYou.mockResolvedValue({
      items: [],
      nextScreening: { sessionId: 'n3', plannedStart: '2027-01-09T20:00:00Z', withNames: ['Mark'], matchTitle: null },
      nightInProgress: { sessionId: 'n1', withNames: ['Craig'], films: 13, yourPicks: 3, matchTitle: null, plannedStart: null, createdAt: new Date().toISOString(), others: 1 },
    })
    renderRow()
    const night = await screen.findByRole('link', { name: /Movie night in progress/ })
    expect(night.getAttribute('href')).toBe('/movie-night/n1')
    expect(night.textContent).toContain('Tonight with Craig')
    expect(night.textContent).toContain('13 films · you’ve picked 3')
    expect(screen.getByRole('link', { name: 'One more is in progress' }).getAttribute('href')).toBe('/movie-night')
    const next = screen.getAllByRole('link').find((link) => link.getAttribute('href') === '/movie-night/n3')
    expect(next && night.compareDocumentPosition(next) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy()
    expect(screen.queryByRole('region', { name: /Needs you/ })).toBeNull()
  })

  it('says so when the read fails, rather than looking like nothing to do', async () => {
    api.fetchNeedsYou.mockRejectedValue(new Error('Server error'))
    renderRow()
    expect(await screen.findByText('Could not check what needs you')).toBeTruthy()
  })

  it('says so offline with nothing kept, rather than looking like nothing to do', async () => {
    onlineManager.setOnline(false)
    try {
      renderRow()
      expect(await screen.findByText('What needs you is not cached here')).toBeTruthy()
      expect(api.fetchNeedsYou).not.toHaveBeenCalled()
    } finally {
      onlineManager.setOnline(true)
    }
  })

  it('asks nothing of the API for nobody signed in', async () => {
    auth.signedIn = false
    renderRow()
    await new Promise((resolve) => setTimeout(resolve, 0))
    expect(api.fetchNeedsYou).not.toHaveBeenCalled()
  })
})

describe('Next movie night beside Needs you — AC2 (#337)', () => {
  const SCREENING = {
    sessionId: '3f2504e0-4f89-41d3-9a0c-0305e82c3901',
    plannedStart: '2026-11-07T20:00:00Z',
    withNames: ['Craig'],
    matchTitle: 'The Thing',
  }

  // A date in the reader's own year is written without it, so today is pinned to the screening's.
  beforeEach(() => { vi.spyOn(Date, 'now').mockReturnValue(Date.parse('2026-11-05T12:00:00Z')) })
  afterEach(() => { vi.mocked(Date.now).mockRestore() })

  it('names the film once it is settled (AL4, #422)', async () => {
    api.fetchNeedsYou.mockResolvedValue({ items: [], nextScreening: { ...SCREENING, settled: true } })
    renderRow()
    expect((await screen.findByRole('link', { name: /Next movie night/ })).textContent).toContain('with Craig · the film is The Thing')
  })

  it('shows the next screening from the same read, with nothing else to do', async () => {
    api.fetchNeedsYou.mockResolvedValue({ items: [], nextScreening: SCREENING })
    renderRow()
    const link = await screen.findByRole('link', { name: /Next movie night/ })
    expect(link.getAttribute('href')).toBe(`/movie-night/${SCREENING.sessionId}`)
    expect(link.textContent).toContain('7 Nov, 20:00')
    expect(link.textContent).toContain("with Craig · it's a match: The Thing")
    expect(screen.queryByRole('region', { name: /Needs you/ })).toBeNull()
    expect(api.fetchNeedsYou).toHaveBeenCalledTimes(1)
  })

  it('sits under the jobs when there are both', async () => {
    api.fetchNeedsYou.mockResolvedValue({ items: [BASE], nextScreening: { ...SCREENING, withNames: [], matchTitle: null } })
    renderRow()
    const row = await screen.findByRole('region', { name: /Needs you/ })
    const screening = screen.getByRole('link', { name: /Next movie night/ })
    expect(row.compareDocumentPosition(screening)).toBe(Node.DOCUMENT_POSITION_FOLLOWING)
    expect(screening.textContent).toContain('just you so far')
  })
})

describe('Cinema trips in Needs you and the top slot — AC5 (#345)', () => {
  const TRIP = '3f2504e0-4f89-41d3-9a0c-0305e82c3501'
  const invite = {
    kind: 'tripInvite' as const, tripId: TRIP, filmTitle: 'Wild Horse Nine', posterPath: null, venueName: 'ODEON Glasgow Quay',
    venueTimezone: 'Europe/London', startsAtUtc: '2026-11-09T20:10:00Z', proposerName: 'Craig', fromName: null, flag: null,
  }
  const nextTrip = { tripId: TRIP, filmTitle: 'Wild Horse Nine', venueName: 'ODEON Glasgow Quay', venueTimezone: 'Europe/London', startsAtUtc: '2026-11-09T20:10:00Z', withNames: ['Craig'], ticketsBooked: 0, peopleGoing: 2 }
  const screening = (plannedStart: string) => ({ sessionId: '3f2504e0-4f89-41d3-9a0c-0305e82c3401', plannedStart, withNames: ['Craig'], matchTitle: null })
  // AR1 (#449): the trip has the slot only the day before and on the day, so these read the clock
  // on Sunday 8 Nov, the day before Wild Horse Nine. Only Date is faked; timers still run.
  beforeEach(() => {
    vi.useFakeTimers({ toFake: ['Date'] })
    vi.setSystemTime(new Date('2026-11-08T12:00:00Z'))
  })
  afterEach(() => {
    vi.useRealTimers()
  })

  it('puts a trip waiting for the reader’s reply before the discs, opening the trip', async () => {
    api.fetchNeedsYou.mockResolvedValue({ items: [BASE], nextScreening: null, trips: [invite], nextTrip: null })
    renderRow()
    const row = await screen.findByRole('region', { name: /Needs you/ })
    // AE9: each row's own link comes first; its label is a link to whose it is.
    const links = within(row).getAllByRole('listitem').map((li) => within(li).getAllByRole('link')[0])
    expect(links.map((link) => link.getAttribute('href'))).toEqual([`/movie-night/trips/${TRIP}`, `/loans?view=back&loan=${BASE.loanId}`])
    expect(links[0].textContent).toContain('Craig invited you: Wild Horse Nine, Mon 9 Nov 20:10')
    expect(within(row).getByText('2')).toBeTruthy()
  })

  it('gives the top slot to the next trip the day before, when it is sooner than the next screening', async () => {
    api.fetchNeedsYou.mockResolvedValue({ items: [], nextScreening: screening('2026-11-12T19:00:00Z'), trips: [], nextTrip })
    renderRow()
    const card = await screen.findByRole('link', { name: 'Next cinema trip: Wild Horse Nine, Mon 9 Nov 20:10 at ODEON Glasgow Quay, with Craig' })
    expect(card.textContent).toContain('Next cinema trip')
    expect(card.getAttribute('href')).toBe(`/movie-night/trips/${TRIP}`)
    expect(screen.queryByText(/Next movie night/)).toBeNull()
    // AN1 (#430): whether the people going have tickets, said and described.
    expect(document.getElementById(card.getAttribute('aria-describedby') ?? '')?.textContent).toBe('Tickets not booked yet')
  })

  it('says on the next trip when tickets are booked, or for how many (AN1, #430)', async () => {
    api.fetchNeedsYou.mockResolvedValue({ items: [], nextScreening: null, trips: [], nextTrip: { ...nextTrip, ticketsBooked: 2 } })
    renderRow()
    expect(await screen.findByText('Tickets booked')).toBeTruthy()
    cleanup()
    api.fetchNeedsYou.mockResolvedValue({ items: [], nextScreening: null, trips: [], nextTrip: { ...nextTrip, ticketsBooked: 1, peopleGoing: 3 } })
    renderRow()
    expect(await screen.findByText('Tickets booked for 1 of 3')).toBeTruthy()
  })

  it('keeps the screening in the slot when the screening is sooner', async () => {
    api.fetchNeedsYou.mockResolvedValue({ items: [], nextScreening: screening('2026-11-08T19:00:00Z'), trips: [], nextTrip })
    renderRow()
    expect(await screen.findByText('Next movie night')).toBeTruthy()
    expect(screen.queryByRole('link', { name: /^Next cinema trip: Wild Horse Nine/ })).toBeNull()
  })

  it('leaves a trip two days off out of the slot, for the next screening or for nothing (AR1, #449)', async () => {
    vi.setSystemTime(new Date('2026-11-07T12:00:00Z'))
    api.fetchNeedsYou.mockResolvedValue({ items: [], nextScreening: screening('2026-11-12T19:00:00Z'), trips: [], nextTrip })
    renderRow()
    expect(await screen.findByText('Next movie night')).toBeTruthy()
    expect(screen.queryByRole('link', { name: /^Next cinema trip/ })).toBeNull()
    cleanup()
    // With only the trip, Home's Needs you draws nothing at all: no empty wrapper to leave a gap.
    api.fetchNeedsYou.mockResolvedValue({ items: [], nextScreening: null, trips: [], nextTrip })
    const client = new QueryClient({ defaultOptions: { queries: { retry: false } } })
    const { container } = render(<QueryClientProvider client={client}><MemoryRouter><NeedsYouRow /></MemoryRouter></QueryClientProvider>)
    await vi.waitFor(() => expect(client.getQueryCache().getAll().find((query) => query.queryKey[0] === 'needs-you')?.state.status).toBe('success'))
    expect(container.innerHTML).toBe('')
  })

  it('gives the trip the slot on the day itself (AR1, #449)', async () => {
    vi.setSystemTime(new Date('2026-11-09T18:00:00Z'))
    api.fetchNeedsYou.mockResolvedValue({ items: [], nextScreening: null, trips: [], nextTrip })
    renderRow()
    expect(await screen.findByRole('link', { name: /^Next cinema trip: Wild Horse Nine/ })).toBeTruthy()
  })
})


it('exposes every item, reviews included, through the one overflow to Needs you (AE8)', async () => {
  const reviews = Array.from({ length: 3 }, (_, i) => ({
    id: `review-${i}`, title: `Review disc ${i}`, question: 'Inspect the physical disc', status: 'open',
  }))
  api.fetchNeedsYou.mockResolvedValue({ items: Array.from({ length: 5 }, (_, i) => item({ loanId: `loan-${i}` })), reviews })
  renderRow()
  expect((await screen.findByRole('link', { name: 'See all 8 on Needs you' })).getAttribute('href')).toBe('/needs-you')
  expect(screen.queryByText('Review disc 0')).toBeNull()
})

it('shows only what is on the reader, never the other keeper’s items (AQ2, #445, superseding AE8 on Home)', async () => {
  const craig = { profileId: 'p-craig', name: 'Craig' }
  const mark = { profileId: 'p-mark', name: 'Mark' }
  const trip = {
    tripId: '3f2504e0-4f89-41d3-9a0c-0305e82c3401', filmTitle: 'Wild Horse Nine', posterPath: null, venueName: 'ODEON Glasgow Quay',
    venueTimezone: 'Europe/London', startsAtUtc: '2026-11-09T20:10:00Z', proposerName: 'Craig', fromName: null, flag: null,
  }
  api.fetchNeedsYou.mockResolvedValue({
    items: [
      item({ kind: 'handOver', movieTitle: 'The Thing', loanId: 'loan-thing', borrowerName: 'Mark', neededBy: '2026-11-12', owner: craig }),
      item({ movieTitle: 'Pulp Fiction', loanId: 'loan-pulp', owner: mark }),
    ],
    trips: [
      { ...trip, kind: 'tripWithdrawn', flag: 'withdrawn', owner: craig },
      { ...trip, kind: 'tripInvite', tripId: '3f2504e0-4f89-41d3-9a0c-0305e82c3402', owner: mark },
    ],
    reviews: [
      { id: 'review-craig', title: 'Check a box', question: 'Is it one box?', status: 'open', assignedTo: 'p-craig', assigneeName: 'Craig' },
    ],
  })
  renderRow()
  const row = await screen.findByRole('region', { name: /Needs you/ })
  const rows = within(row).getAllByRole('listitem').map((li) => li.textContent ?? '')
  // Mark's own only: his invitation and the disc to put back. Craig's three are on the Needs you
  // page, under "Waiting on others" (AssignedReviewsPage.test.tsx).
  expect(rows).toHaveLength(2)
  expect(rows[0]).toContain('Craig invited you: Wild Horse Nine')
  expect(rows[0]).toMatch(/You$/)
  expect(rows[1]).toContain('Put back Pulp Fiction')
  expect(within(row).queryByText(/no longer lists Craig’s Wild Horse Nine time/)).toBeNull()
  expect(within(row).queryByText(/Craig to hand over The Thing/)).toBeNull()
  expect(within(row).queryByText(/For Craig/)).toBeNull()
  expect(within(row).queryByRole('link', { name: 'Craig’s: open their page' })).toBeNull()
  // AE9 (#355): the label still opens whose it is: You, for the reader's own.
  expect(within(row).getAllByRole('link', { name: 'Yours: open You' })[0].getAttribute('href')).toBe('/you')
  expect(within(row).getByText('2')).toBeTruthy()
  expect(within(row).queryByRole('link', { name: /See all/ })).toBeNull()
})

it('shows an assigned review on Home even without loans or trips', async () => {
  api.fetchNeedsYou.mockResolvedValue({ items: [], reviews: [{ id: 'review-1', title: "Check Titanic's Blu-ray", question: 'Inspect the disc', status: 'open' }] })
  renderRow()
  expect((await screen.findByRole('link', { name: /Check Titanic/ })).getAttribute('href')).toBe('/needs-you?review=review-1')
  expect(screen.getByText('Inspect the disc')).not.toBeNull()
})

it('keeps a question you answered off your Home: it is the admin’s move now (AQ2, #445)', async () => {
  api.fetchNeedsYou.mockResolvedValue({ items: [], reviews: [{ id: 'review-1', title: "Check Titanic's Blu-ray", question: 'Inspect the disc', status: 'answered' }] })
  renderRow()
  await vi.waitFor(() => expect(api.fetchNeedsYou).toHaveBeenCalled())
  // AG3's words, "You answered · waiting for the admin", are on the Needs you page instead.
  await vi.waitFor(() => expect(screen.queryByRole('region', { name: /Needs you/ })).toBeNull())
  expect(screen.queryByText(/Check Titanic/)).toBeNull()
})

describe('AG3 (UX54-03): Needs you rows are labelled by whose move it is', () => {
  const MARK = '3f2504e0-4f89-41d3-9a0c-0305e82c3999'
  const answered = { id: 'review-a', title: "Check Titanic's Blu-ray", question: 'Which film?', status: 'answered' as const, assignedTo: MARK, assigneeName: 'Mark' }
  const open = { id: 'review-o', title: 'Check Shetland Series 5', question: 'One series?', status: 'open' as const, assignedTo: MARK, assigneeName: 'Mark' }

  it('gives the admin an answered review as their own, first, "Apply the answer", not under the viewer’s name', async () => {
    auth.craig = true
    api.fetchAttention.mockResolvedValue({ items: [], checkedAt: null })
    api.fetchNeedsYou.mockResolvedValue({ items: [], trips: [], reviews: [open, answered] })
    renderRow()
    const card = await screen.findByRole('region', { name: /Needs you/ })
    const rows = within(card).getAllByRole('listitem').map((li) => li.textContent ?? '')
    // The admin's own move is on Home; Mark's open question is Mark's, so not on Craig's Home
    // (AQ2, #445): it is under "Waiting on others" on the Needs you page.
    expect(rows).toHaveLength(1)
    expect(rows[0]).toContain("Check Titanic's Blu-ray")
    expect(rows[0]).toContain('Apply Mark’s answer')
    expect(rows[0]).toMatch(/You$/)
    expect(rows[0]).not.toContain('For Mark')
    expect(within(card).queryByText(/One series\?/)).toBeNull()
  })

  it('shows the viewer what is still theirs, and leaves one waiting on the admin off Home (AQ2)', async () => {
    auth.craig = false
    api.fetchNeedsYou.mockResolvedValue({ items: [], trips: [], reviews: [{ ...answered, assignedTo: 'p-mark' }, { ...open, assignedTo: 'p-mark' }] })
    renderRow()
    const card = await screen.findByRole('region', { name: /Needs you/ })
    const rows = within(card).getAllByRole('listitem').map((li) => li.textContent ?? '')
    expect(rows).toHaveLength(1)
    expect(rows[0]).toContain('Check Shetland Series 5')
    expect(rows[0]).toMatch(/You$/)
    expect(within(card).queryByText('You answered · waiting for the admin')).toBeNull()
  })
})

describe('AF1 (#372): Mark puts every disc back, and Craig’s Needs attention is part of Needs you', () => {
  const craig = { profileId: 'p-craig', name: 'Craig' }
  const mark = { profileId: 'p-mark', name: 'Mark' }
  const NOTE = '3f2504e0-4f89-41d3-9a0c-0305e82c3601'
  const problem = (key: string, message: string) => ({
    key, message, since: '2026-11-06T08:00:00Z', noteId: null, fromProfileId: null, fromName: null, body: null,
  })

  it('leaves a disc Craig gave back off his Home: it is Mark’s to put back (AQ2, #445)', async () => {
    auth.craig = true
    api.fetchAttention.mockResolvedValue({ items: [], checkedAt: null })
    api.fetchNeedsYou.mockResolvedValue({ items: [item({ movieTitle: 'Halloween', borrowerIsYou: true, owner: mark })] })
    renderRow()
    await vi.waitFor(() => expect(api.fetchNeedsYou).toHaveBeenCalled())
    await vi.waitFor(() => expect(api.fetchAttention).toHaveBeenCalled())
    // "Mark to put back Halloween" is on the Needs you page, under "Waiting on others".
    expect(screen.queryByRole('region', { name: /Needs you/ })).toBeNull()
    expect(screen.queryByText(/Mark to put back Halloween/)).toBeNull()
  })

  it('puts Craig’s app problems after his own items, labelled App, and Mark’s nowhere on Home (AQ2)', async () => {
    auth.craig = true
    api.fetchNeedsYou.mockResolvedValue({
      items: [
        item({ kind: 'overdue', movieTitle: 'Glass Orchard', loanId: 'loan-glass', borrowerName: 'Dave', lentDate: '2026-10-18', returnedDate: null, daysOut: 26, owner: craig }),
        item({ movieTitle: 'Halloween', loanId: 'loan-halloween', owner: mark }),
      ],
    })
    api.fetchAttention.mockResolvedValue({
      checkedAt: '2026-11-13T08:00:00Z',
      items: [
        problem('identify:year-doubt', '1 identified film has a disc page or review for another year.'),
        problem('check:stale', 'The daily check has not run since 11 Nov.'),
      ],
    })
    renderRow()
    const row = await screen.findByRole('region', { name: /Needs you/ })
    await vi.waitFor(() => expect(within(row).getAllByRole('listitem')).toHaveLength(3))
    const entries = within(row).getAllByRole('listitem')
    const words = entries.map((entry) => entry.textContent ?? '')
    expect(words[0]).toContain('Ask Dave for Glass Orchard')
    expect(words[1]).toContain('1 identified film has a disc page')
    expect(words[2]).toContain('The daily check has not run')
    expect(within(row).queryByText(/Mark to put back Halloween/)).toBeNull()
    // An App row opens where its Needs attention line did; one with nowhere to open says why.
    expect(within(entries[1]).getByRole('link').getAttribute('href')).toBe('/identify#identify-doubts-heading')
    expect(entries[1].textContent).toContain('Since 6 Nov · Open films in doubt')
    expect(within(entries[2]).queryByRole('link')).toBeNull()
    expect(entries[2].textContent).toContain('Railway')
    expect(within(entries[1]).getByText('App')).toBeTruthy()
    expect(within(row).getByText('3')).toBeTruthy()
    // No card of its own any more.
    expect(screen.queryByRole('heading', { name: 'Needs attention' })).toBeNull()
  })

  it('leaves somebody else’s phone off Craig’s Home: only they can fix it (AQ3, #446)', async () => {
    auth.craig = true
    api.fetchNeedsYou.mockResolvedValue({ items: [] })
    api.fetchAttention.mockResolvedValue({
      checkedAt: '2026-11-13T08:00:00Z',
      items: [
        { ...problem('person:p-scott:notifications', 'Scott has no phone getting notifications.'), aboutProfileId: '3f2504e0-4f89-41d3-9a0c-0305e82c3611', aboutName: 'Scott' },
        problem('identify:year-doubt', '2 identified films have a disc page or review for another year.'),
      ],
    })
    renderRow()
    const row = await screen.findByRole('region', { name: /Needs you/ })
    await vi.waitFor(() => expect(within(row).getAllByRole('listitem')).toHaveLength(1))
    expect(within(row).getByText(/2 identified films/)).toBeTruthy()
    expect(within(row).queryByText(/Scott/)).toBeNull()
  })

  it('speaks to the admin on their own rows, never of them by name (AS1, UX62-04)', async () => {
    auth.craig = true
    api.fetchNeedsYou.mockResolvedValue({ items: [] })
    api.fetchAttention.mockResolvedValue({
      checkedAt: '2026-11-13T08:00:00Z',
      items: [
        problem('job:cron-reminders', 'The 08:00 job hasn’t run since 11 Nov.'),
        { ...problem('person:p-craig:notifications', 'Craig has no phone getting notifications.'), aboutProfileId: 'p-craig', aboutName: 'Craig' },
        problem('check:failed:assistant_key', 'The daily check could not run its assistant key check (KeyError); the other checks ran.'),
      ],
    })
    renderRow()
    const row = await screen.findByRole('region', { name: /Needs you/ })
    await vi.waitFor(() => expect(within(row).getAllByRole('listitem')).toHaveLength(3))
    const [job, phone, check] = within(row).getAllByRole('listitem').map((entry) => entry.textContent ?? '')
    expect(job).toContain('Check this scheduled job in Railway.')
    expect(phone).toContain('Your phone is not getting notifications.')
    expect(phone).toContain('Open your device settings')
    expect(check).toContain('Check the 08:00 job’s log in Railway.')
    // The one person who can act is never told to ask themselves, nor named on their own row.
    expect(within(row).queryByText(/Ask Craig/)).toBeNull()
    expect(within(row).queryByText(/Craig has no phone/)).toBeNull()
  })

  it('hides Home’s card when the only problem is somebody else’s phone (AQ3)', async () => {
    auth.craig = true
    api.fetchNeedsYou.mockResolvedValue({ items: [] })
    api.fetchAttention.mockResolvedValue({
      checkedAt: null,
      items: [{ ...problem('person:p-scott:notifications', 'Scott has no phone getting notifications.'), aboutProfileId: '3f2504e0-4f89-41d3-9a0c-0305e82c3611', aboutName: 'Scott' }],
    })
    renderRow()
    await vi.waitFor(() => expect(api.fetchAttention).toHaveBeenCalled())
    await vi.waitFor(() => expect(api.fetchNeedsYou).toHaveBeenCalled())
    expect(screen.queryByRole('region', { name: /Needs you/ })).toBeNull()
  })

  it('shows Craig a line from Mark as Mark’s row, which he clears', async () => {
    auth.craig = true
    api.fetchAttention.mockResolvedValue({
      checkedAt: null,
      items: [{ key: `note:${NOTE}`, message: 'Mark says: the Alien disc is in the Lounge', since: '2026-11-12T10:00:00Z', noteId: NOTE, fromProfileId: 'p-mark', fromName: 'Mark', body: 'the Alien disc is in the Lounge' }],
    })
    renderRow()
    const row = await screen.findByRole('region', { name: /Needs you/ })
    const [line] = within(row).getAllByRole('listitem')
    expect(line.textContent).toContain('the Alien disc is in the Lounge')
    expect(line.textContent).toContain('Tell Craig · 12 Nov')
    expect(within(line).getByRole('link', { name: 'Mark’s: open their page' }).getAttribute('href')).toBe('/people/p-mark')
    fireEvent.click(within(line).getByRole('button', { name: /Clear/ }))
    await vi.waitFor(() => expect(api.clearCraigNote).toHaveBeenCalledWith(NOTE))
  })

  it('never leaves what has stopped to See all, past Home’s five', async () => {
    auth.craig = true
    api.fetchNeedsYou.mockResolvedValue({
      items: Array.from({ length: 6 }, (_, index) => item({ movieTitle: `Film ${String(index)}`, loanId: `loan-${String(index)}`, owner: craig })),
    })
    api.fetchAttention.mockResolvedValue({ checkedAt: null, items: [problem('job:cron-ebay', 'The eBay job has not run since 10 Nov.')] })
    renderRow()
    const row = await screen.findByRole('region', { name: /Needs you/ })
    await vi.waitFor(() => expect(within(row).getByText(/The eBay job has not run/)).toBeTruthy())
    expect(within(row).getAllByRole('listitem')).toHaveLength(6)
    expect(within(row).getByRole('link', { name: 'See all 7 on Needs you' })).toBeTruthy()
  })

  it('shows every app row beside Craig’s own, and none of Mark’s items (AQ2, #445)', async () => {
    auth.craig = true
    api.fetchNeedsYou.mockResolvedValue({
      items: [
        ...Array.from({ length: 3 }, (_, index) => item({ movieTitle: `Own ${String(index)}`, loanId: `own-${String(index)}`, owner: craig })),
        ...Array.from({ length: 3 }, (_, index) => item({ movieTitle: `Marks ${String(index)}`, loanId: `mark-${String(index)}`, owner: mark })),
      ],
    })
    api.fetchAttention.mockResolvedValue({
      checkedAt: null,
      items: ['job:cron-ebay', 'job:cron-scrape', 'check:stale'].map((key) => problem(key, `Problem ${key}`)),
    })
    renderRow()
    const row = await screen.findByRole('region', { name: /Needs you/ })
    await vi.waitFor(() => expect(within(row).getByText('Problem check:stale')).toBeTruthy())
    const words = within(row).getAllByRole('listitem').map((entry) => entry.textContent ?? '')
    // Craig's three, then the three app rows; Mark's three are on the Needs you page only.
    expect(words).toHaveLength(6)
    expect(words.slice(0, 3).every((text) => text.includes('Own'))).toBe(true)
    expect(words.slice(3, 6).every((text) => text.includes('Problem'))).toBe(true)
    expect(within(row).queryByText(/Mark to put back/)).toBeNull()
    expect(within(row).queryByRole('link', { name: /See all/ })).toBeNull()
  })

  it('shows the app’s problems with nothing else waiting', async () => {
    auth.craig = true
    api.fetchAttention.mockResolvedValue({ checkedAt: null, items: [problem('database:size', 'The database is 80% full.')] })
    renderRow()
    const row = await screen.findByRole('region', { name: /Needs you/ })
    expect(within(row).getByText('The database is 80% full.')).toBeTruthy()
  })

  it('never asks the API for the app’s problems for Mark', async () => {
    api.fetchNeedsYou.mockResolvedValue({ items: [item({ owner: mark })] })
    renderRow()
    await screen.findByRole('region', { name: /Needs you/ })
    expect(api.fetchAttention).not.toHaveBeenCalled()
    expect(screen.queryByText('App')).toBeNull()
  })
})

describe('AG11 (#390): a resolved want question is nobody’s move', () => {
  const MARK = '3f2504e0-4f89-41d3-9a0c-0305e82c3999'
  const shoes = { id: 'review-s', title: "Check Dead Man's Shoes on Wanted", question: 'Which film?', assignedTo: MARK, assigneeName: 'Mark' }

  it('drops a resolved review where an answered one is the admin’s "Apply the answer"', async () => {
    auth.craig = true
    api.fetchAttention.mockResolvedValue({ items: [], checkedAt: null })
    api.fetchNeedsYou.mockResolvedValue({ items: [], trips: [], reviews: [{ ...shoes, status: 'resolved' }, { ...shoes, id: 'review-b', title: 'Check Bad Lieutenant on Wanted', status: 'answered' }] })
    renderRow()
    const card = await screen.findByRole('region', { name: /Needs you/ })
    const rows = within(card).getAllByRole('listitem').map((li) => li.textContent ?? '')
    expect(rows).toHaveLength(1)
    expect(rows[0]).toContain('Check Bad Lieutenant on Wanted')
    expect(rows[0]).toContain('Apply Mark’s answer')
    expect(within(card).queryByText(/Dead Man's Shoes/)).toBeNull()
  })

  it('leaves the viewer nothing to do on it either', async () => {
    auth.craig = false
    api.fetchNeedsYou.mockResolvedValue({ items: [], trips: [], reviews: [{ ...shoes, assignedTo: 'p-mark', status: 'resolved' }] })
    renderRow()
    await vi.waitFor(() => expect(api.fetchNeedsYou).toHaveBeenCalled())
    expect(screen.queryByText(/Dead Man's Shoes/)).toBeNull()
  })
})
