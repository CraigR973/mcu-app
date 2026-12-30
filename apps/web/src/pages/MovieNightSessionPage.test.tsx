// @vitest-environment happy-dom
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { cleanup, fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import { MemoryRouter, Route, Routes } from 'react-router'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { fieldTime } from '@/lib/planned-time'
import MovieNightSessionPage from './MovieNightSessionPage'

const CRAIG = '11111111-1111-4111-8111-111111111111'
const MARK = '22222222-2222-4222-8222-222222222222'
const SAM = '33333333-3333-4333-8333-333333333333'
const SESSION_ID = '3f2504e0-4f89-41d3-9a0c-0305e82c3401'
const MOVIE_ID = '3f2504e0-4f89-41d3-9a0c-0305e82c3402'

const mocks = vi.hoisted(() => ({
  addToMovieList: vi.fn(),
  copyMovieNight: vi.fn(),
  endMovieNight: vi.fn(),
  fetchCopyFilms: vi.fn(),
  fetchMovieIdeas: vi.fn(),
  fetchMovieList: vi.fn(),
  fetchMovieNight: vi.fn(),
  fetchSearch: vi.fn(),
  fetchSearchBeyond: vi.fn(),
  fetchWatchlists: vi.fn(),
  removeListFilm: vi.fn(),
  moveMovieNight: vi.fn(),
  sayCantMakeIt: vi.fn(),
  sendMovieNight: vi.fn(),
  settleMovieNight: vi.fn(),
  streamMovieNightEvents: vi.fn(),
  upvoteListFilm: vi.fn(),
}))
const auth = vi.hoisted(() => ({ id: '11111111-1111-4111-8111-111111111111', displayName: 'Craig' }))

vi.mock('@/lib/movie-night-api', () => mocks)
// The search box and the poster are the shell's, and call through its module (#436).
vi.mock('@/lib/api-core', async (original) => ({
  ...(await original<typeof import('@/lib/api-core')>()),
  fetchSearch: mocks.fetchSearch,
  fetchSearchBeyond: mocks.fetchSearchBeyond,
  posterUrl: (path: string | null) => path ?? '/placeholder-poster.svg',
}))
vi.mock('@/context/auth', () => ({
  useAuth: () => ({ profile: { id: auth.id, displayName: auth.displayName, role: 'admin', hasPin: true, onboardingCompleted: true } }),
}))

/** A live stream that stays open and says nothing, as a quiet night's does. */
async function* quiet() {
  await new Promise(() => undefined)
  yield* []
}

const SEEN = '2026-11-11T19:58:00Z'
const YOU_IN = { id: CRAIG, displayName: 'Craig', invited: false, lastSeen: SEEN, told: null, cantMakeIt: false }
const MARK_HERE = { id: MARK, displayName: 'Mark', invited: true, lastSeen: SEEN, told: null, cantMakeIt: false }
const SAM_ASKED = { id: SAM, displayName: 'Sam', invited: true, lastSeen: null, told: null as unknown, cantMakeIt: false }
const OPEN = {
  id: SESSION_ID, status: 'open', filters: {}, inviteToken: 'long-private-invite-token',
  invitePath: '/movie-night/join/long-private-invite-token', participantCount: 3,
  plannedStart: null as string | null, createdAt: new Date().toISOString(), endedAt: null as string | null,
  people: [YOU_IN, MARK_HERE, SAM_ASKED], invitable: [] as { id: string; displayName: string }[],
  match: null as unknown, settled: null as unknown, startedById: CRAIG,
}
const EXORCIST = {
  suggestionId: 'exorcist', movieId: MOVIE_ID, title: 'The Exorcist', year: 1973, posterPath: '/exorcist.jpg', runtimeMinutes: 122,
  places: [{ location: 'Lounge', section: 'Lounge', shelf: 'Left' }], loggedAt: null as string | null,
}
const SETTLED = { ...OPEN, match: EXORCIST, settled: { film: EXORCIST, at: SEEN, by: { id: CRAIG, displayName: 'Craig' } } }
const HEAT = { ...EXORCIST, suggestionId: 'heat', title: 'Heat' }
const CARD = {
  id: 'card-1', movieId: MOVIE_ID, tmdbId: null, title: 'The Exorcist', year: 1973, posterPath: null, runtimeMinutes: 122,
  places: EXORCIST.places, owned: true, upvotes: [{ id: MARK, displayName: 'Mark' }], mine: false, goingUpvotes: 1,
}
const LIST = { items: [CARD], total: 1, addedId: null, alreadyThere: false }

function renderPage() {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false }, mutations: { retry: false } } })
  const page = () => (
    <QueryClientProvider client={client}>
      <MemoryRouter initialEntries={[`/movie-night/${SESSION_ID}`]}>
        <Routes>
          <Route path="/movie-night/:id" element={<MovieNightSessionPage />} />
        </Routes>
      </MemoryRouter>
    </QueryClientProvider>
  )
  const view = render(page())
  return { client, again: () => view.rerender(page()) }
}

const theList = async () => within(await screen.findByRole('list', { name: 'The list' }))
const button = (name: string) => screen.getByRole('button', { name })

const COPYABLE = {
  items: [
    { id: 'card-alien', title: 'Alien', year: 1979, posterPath: null },
    { id: 'card-heat', title: 'Heat', year: 1995, posterPath: null },
  ],
}

beforeEach(() => {
  auth.id = CRAIG
  auth.displayName = 'Craig'
  for (const call of Object.values(mocks)) call.mockReset()
  mocks.fetchMovieNight.mockResolvedValue(OPEN)
  mocks.fetchCopyFilms.mockResolvedValue(COPYABLE)
  mocks.fetchMovieList.mockResolvedValue(LIST)
  mocks.fetchWatchlists.mockResolvedValue({ items: [], total: 0, people: [] })
  mocks.fetchSearch.mockResolvedValue({ items: [], total: 0 })
  mocks.fetchSearchBeyond.mockResolvedValue({ query: '', items: [], unavailable: false })
  mocks.streamMovieNightEvents.mockImplementation(() => quiet())
})
afterEach(() => {
  cleanup()
  vi.restoreAllMocks()
  vi.unstubAllGlobals()
})

describe('MovieNightSessionPage — the night’s own list (AU2, #475)', () => {
  it('shows who is on it and its list ordered for it, with a film chosen by one tap', async () => {
    mocks.settleMovieNight.mockResolvedValue(SETTLED)
    renderPage()
    const list = await theList()
    expect(mocks.fetchMovieList).toHaveBeenCalledWith({ nightId: SESSION_ID })
    expect(list.getByText('Upvoted by Mark')).not.toBeNull()
    expect(within(screen.getByRole('list', { name: 'Who’s in' })).getByText('Not opened yet')).not.toBeNull()
    expect(screen.queryByRole('button', { name: /I’m done/ })).toBeNull()

    fireEvent.click(list.getByRole('button', { name: 'Watch this tonight: The Exorcist' }))

    expect(await screen.findByRole('heading', { level: 1, name: 'Tonight’s film' })).not.toBeNull()
    expect(mocks.settleMovieNight).toHaveBeenCalledWith(SESSION_ID, 'card-1')
    expect(screen.queryByRole('list', { name: 'The list' })).toBeNull()
  })

  it('says what is on, where the disc is and who knows, and another can be chosen', async () => {
    const people = [YOU_IN, { ...MARK_HERE, told: { state: 'told', at: SEEN, why: null } }, { ...SAM_ASKED, told: { state: 'notTold', at: null, why: 'noPhone' } }]
    mocks.fetchMovieNight.mockResolvedValue({ ...SETTLED, people })
    mocks.settleMovieNight.mockResolvedValue(OPEN)
    renderPage()
    expect(await screen.findByRole('heading', { level: 2, name: 'The Exorcist' })).not.toBeNull()
    expect(screen.getByRole('link', { name: 'About the film' }).getAttribute('href')).toBe(`/movies/${MOVIE_ID}`)
    expect(screen.getByRole('list', { name: 'Where the disc is' }).textContent).toContain('Lounge')
    const who = within(screen.getByRole('region', { name: 'Who’s in' }))
    expect(who.getByText(/^Sam has no phone set up for notifications/)).not.toBeNull()
    expect(who.getByText('Mark has been told.')).not.toBeNull()

    fireEvent.click(button('Choose another film'))
    await theList()
    expect(mocks.settleMovieNight).toHaveBeenCalledWith(SESSION_ID, null)
  })

  it('lets somebody who was asked say they can’t make it, and come back', async () => {
    mocks.fetchMovieNight.mockResolvedValue({ ...OPEN, startedById: MARK })
    mocks.sayCantMakeIt.mockResolvedValue({ ...OPEN, startedById: MARK, people: [{ ...YOU_IN, cantMakeIt: true }, MARK_HERE] })
    renderPage()
    expect(await screen.findByRole('heading', { level: 1, name: 'Mark wants a film for tonight' })).not.toBeNull()
    fireEvent.click(button('Can’t make it'))

    expect(await screen.findByRole('heading', { level: 1, name: 'You can’t make it tonight' })).not.toBeNull()
    expect(button('I can make it after all')).not.toBeNull()
  })

  it('says why a change was refused, and shows the night as it now is', async () => {
    mocks.fetchMovieNight.mockResolvedValueOnce(OPEN).mockResolvedValue({ ...SETTLED, settled: { ...SETTLED.settled, film: HEAT, by: { id: MARK, displayName: 'Mark' } } })
    mocks.settleMovieNight.mockRejectedValue(new Error('Somebody has just chosen Heat'))
    renderPage()
    fireEvent.click(await screen.findByRole('button', { name: 'Watch this tonight: The Exorcist' }))

    expect(await screen.findByRole('heading', { level: 2, name: 'Heat' })).not.toBeNull()
    expect((await screen.findByRole('alert')).textContent).toBe('Somebody has just chosen Heat')
  })

  it('keeps the film and the list of a night that is over, to read and to copy', async () => {
    mocks.copyMovieNight.mockResolvedValue({ ...OPEN, id: 'again' })
    mocks.fetchMovieNight.mockResolvedValue({ ...SETTLED, status: 'ended', endedAt: '2026-11-12T11:00:00Z' })
    renderPage()
    expect((await screen.findByText('The Exorcist')).tagName).toBe('H2')
    expect(screen.getByText('Movie night · this one has ended')).not.toBeNull()
    expect((await theList()).getByText('Upvoted by Mark')).not.toBeNull()
    expect(screen.queryByRole('button', { name: /^Upvote |Watch this|Add a film/ })).toBeNull()
    fireEvent.click(screen.getByRole('button', { name: 'Copy to a new date' }))
    expect(await screen.findByText('Films to bring: 2 of 2')).not.toBeNull()
    fireEvent.click(screen.getByRole('button', { name: /^Copy and ask / }))
    await waitFor(() => expect(mocks.copyMovieNight).toHaveBeenCalledWith(SESSION_ID, undefined, undefined))
  })

  it('brings only the films left ticked, or none of them (AU4, #477)', async () => {
    mocks.copyMovieNight.mockReturnValue(new Promise(() => undefined))
    mocks.fetchMovieNight.mockResolvedValue({ ...SETTLED, status: 'ended', endedAt: '2026-11-12T11:00:00Z' })
    renderPage()
    fireEvent.click(await screen.findByRole('button', { name: 'Copy to a new date' }))
    fireEvent.click(await screen.findByRole('checkbox', { name: 'Alien (1979)' }))
    fireEvent.click(screen.getByRole('button', { name: /^Copy and ask / }))
    await waitFor(() => expect(mocks.copyMovieNight).toHaveBeenLastCalledWith(SESSION_ID, undefined, ['card-heat']))
  })

  it('can bring no films at all', async () => {
    mocks.copyMovieNight.mockResolvedValue({ ...OPEN, id: 'again' })
    mocks.fetchMovieNight.mockResolvedValue({ ...SETTLED, status: 'ended', endedAt: '2026-11-12T11:00:00Z' })
    renderPage()
    fireEvent.click(await screen.findByRole('button', { name: 'Copy to a new date' }))
    fireEvent.click(await screen.findByRole('button', { name: 'Select none' }))
    expect(screen.getByText('Films to bring: 0 of 2')).not.toBeNull()
    fireEvent.click(screen.getByRole('button', { name: /^Copy and ask / }))
    await waitFor(() => expect(mocks.copyMovieNight).toHaveBeenCalledWith(SESSION_ID, undefined, []))
  })

  it('renders a failed read as an error', async () => {
    mocks.fetchMovieNight.mockRejectedValue(new Error('No such night'))
    renderPage()
    expect(await screen.findByText('This movie night could not be opened')).not.toBeNull()
  })

  it('names the day of a planned night wherever it would say tonight', async () => {
    mocks.fetchMovieNight.mockResolvedValue({ ...OPEN, plannedStart: new Date(Date.now() + 7 * 86_400_000).toISOString() })
    renderPage()
    expect(await screen.findByRole('button', { name: /^Watch this on \w{3} \d{1,2} \w{3}/ })).not.toBeNull()
  })

  it('asks only the people ticked, with nobody ticked to begin with (AJ2, #411)', async () => {
    mocks.fetchMovieNight.mockResolvedValue({ ...OPEN, people: [YOU_IN], invitable: [{ id: MARK, displayName: 'Mark' }] })
    mocks.sendMovieNight.mockResolvedValue(OPEN)
    renderPage()
    fireEvent.click(await screen.findByRole('button', { name: /Ask someone/ }))
    const sheet = within(screen.getByRole('dialog', { name: 'Ask someone' }))
    expect((sheet.getByRole('button', { name: 'Choose who to ask' }) as HTMLButtonElement).disabled).toBe(true)
    fireEvent.click(sheet.getByRole('checkbox', { name: 'Mark' }))
    fireEvent.click(sheet.getByRole('button', { name: 'Ask Mark' }))
    await waitFor(() => expect(screen.queryByRole('dialog')).toBeNull())
    expect(mocks.sendMovieNight).toHaveBeenCalledWith(SESSION_ID, [MARK])
  })

  describe('another time, and ending it (AL5, #422)', () => {
    const at = (days: number) => new Date(Date.now() + days * 86_400_000)
    const PLANNED = { ...OPEN, plannedStart: at(6).toISOString() }
    const field = () => screen.getByLabelText('When?') as HTMLInputElement

    it('moves it for whoever started it, and says who is told before it does', async () => {
      mocks.fetchMovieNight.mockResolvedValue(PLANNED)
      const later = at(8)
      mocks.moveMovieNight.mockResolvedValue({ ...PLANNED, plannedStart: later.toISOString() })
      renderPage()
      fireEvent.click(await screen.findByRole('button', { name: 'Move it' }))
      const sheet = within(screen.getByRole('dialog', { name: 'Move it to another time' }))
      expect(sheet.getByText('Mark and Sam are told, and asked again if they can make it.')).not.toBeNull()
      // It opens on the time it has, and there is nothing to do until that changes.
      expect(new Date(field().value).toISOString().slice(0, 16)).toBe(PLANNED.plannedStart.slice(0, 16))
      expect((sheet.getByRole('button', { name: 'Pick a new time' }) as HTMLButtonElement).disabled).toBe(true)
      fireEvent.change(field(), { target: { value: fieldTime(at(-1).getTime()) } })
      expect(sheet.getByText('That time has gone. Pick one that’s still to come.')).not.toBeNull()
      fireEvent.change(field(), { target: { value: fieldTime(later.getTime()) } })
      fireEvent.click(sheet.getByRole('button', { name: /^Move it to \w{3} \d{1,2} \w{3}.*, \d\d:\d\d$/ }))

      await waitFor(() => expect(screen.queryByRole('dialog')).toBeNull())
      expect(mocks.moveMovieNight.mock.calls[0][0]).toBe(SESSION_ID)
      expect((mocks.moveMovieNight.mock.calls[0][1] as string).slice(0, 16)).toBe(later.toISOString().slice(0, 16))
      expect(screen.getByRole('button', { name: 'Move it' })).not.toBeNull()
    })

    it('keeps the sheet and says why when it could not be moved', async () => {
      mocks.fetchMovieNight.mockResolvedValue(PLANNED)
      mocks.moveMovieNight.mockRejectedValue(new Error('That movie night has ended'))
      renderPage()
      fireEvent.click(await screen.findByRole('button', { name: 'Move it' }))
      fireEvent.change(field(), { target: { value: fieldTime(at(9).getTime()) } })
      fireEvent.click(screen.getByRole('button', { name: /^Move it to / }))
      expect((await within(screen.getByRole('dialog')).findByRole('alert')).textContent).toBe('That movie night has ended')
      expect(screen.getAllByRole('alert')).toHaveLength(1)
    })

    it('gives tonight’s a time from the foot of the page, and offers it to nobody else', async () => {
      mocks.fetchMovieNight.mockResolvedValue(OPEN)
      const { again } = renderPage()
      fireEvent.click(await screen.findByRole('button', { name: 'Move it' }))
      // Eight tomorrow, unless another time is picked.
      expect(field().value.endsWith('T20:00')).toBe(true)
      expect((screen.getByRole('button', { name: /^Move it to / }) as HTMLButtonElement).disabled).toBe(false)
      fireEvent.click(screen.getByRole('button', { name: 'Close' }))

      auth.id = MARK
      auth.displayName = 'Mark'
      again()
      await theList()
      expect(screen.queryByRole('button', { name: 'Move it' })).toBeNull()
    })

    it('asks before it ends for everyone, saying what becomes of it', async () => {
      mocks.fetchMovieNight.mockResolvedValue(OPEN)
      mocks.endMovieNight.mockResolvedValue({ ...OPEN, status: 'ended', endedAt: new Date().toISOString() })
      renderPage()
      fireEvent.click(await screen.findByRole('button', { name: 'End it for everyone' }))
      const sheet = within(screen.getByRole('dialog', { name: 'End it for everyone?' }))
      expect(sheet.getByText('It’s kept under Past nights with no film. The list stays as it is.')).not.toBeNull()
      fireEvent.click(sheet.getByRole('button', { name: 'Keep it' }))
      expect(screen.queryByRole('dialog')).toBeNull()
      expect(mocks.endMovieNight).not.toHaveBeenCalled()

      fireEvent.click(button('End it for everyone'))
      fireEvent.click(within(screen.getByRole('dialog')).getByRole('button', { name: 'End it for everyone' }))
      expect(await screen.findByText('Movie night · this one has ended')).not.toBeNull()
      expect(mocks.endMovieNight).toHaveBeenCalledWith(SESSION_ID)
      expect(screen.queryByRole('dialog')).toBeNull()
    })

    it('calls off one still to come, and shows whoever was asked how to drop out instead', async () => {
      const asked = { ...PLANNED, startedById: MARK }
      mocks.fetchMovieNight.mockResolvedValue(asked)
      mocks.sayCantMakeIt.mockResolvedValue({ ...asked, people: [{ ...YOU_IN, cantMakeIt: true }, MARK_HERE, SAM_ASKED] })
      renderPage()
      fireEvent.click(await screen.findByRole('button', { name: 'End it for everyone' }))
      const sheet = within(screen.getByRole('dialog', { name: 'Call it off for everyone?' }))
      expect(sheet.getByText('Mark and Sam are told it’s off.')).not.toBeNull()
      expect(sheet.getByRole('button', { name: 'Call it off' })).not.toBeNull()
      fireEvent.click(sheet.getByRole('button', { name: 'It’s only me: I can’t make it' }))

      expect(await screen.findByRole('heading', { level: 1, name: /^You can’t make it on / })).not.toBeNull()
      expect(mocks.sayCantMakeIt).toHaveBeenCalledWith(SESSION_ID, true)
      expect(mocks.endMovieNight).not.toHaveBeenCalled()
      expect(screen.queryByRole('button', { name: 'End it for everyone' })).toBeNull()
    })

    it('says a night ended before its time was called off, and asks nothing of it', async () => {
      mocks.fetchMovieNight.mockResolvedValue({ ...SETTLED, plannedStart: at(2).toISOString(), status: 'ended', endedAt: new Date().toISOString() })
      renderPage()
      expect(await screen.findByText('Movie night · this one was called off')).not.toBeNull()
    })
  })
})
