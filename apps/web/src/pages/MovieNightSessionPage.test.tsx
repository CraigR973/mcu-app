// @vitest-environment happy-dom
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { act, cleanup, fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import { Link, MemoryRouter, Route, Routes } from 'react-router'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { ApiError } from '@/lib/api'
import { fieldTime } from '@/lib/planned-time'
import { londonDate } from '@/lib/utils'
import MovieNightSessionPage from './MovieNightSessionPage'

const CRAIG = '11111111-1111-4111-8111-111111111111'
const MARK = '22222222-2222-4222-8222-222222222222'
const SAM = '33333333-3333-4333-8333-333333333333'

const mocks = vi.hoisted(() => ({
  castMovieNightVote: vi.fn(),
  dealLuckyFilm: vi.fn(),
  endMovieNight: vi.fn(),
  fetchMovieNight: vi.fn(),
  fetchMovieNightCandidates: vi.fn(),
  fetchMovieNights: vi.fn(),
  fetchSearch: vi.fn(),
  fetchSearchBeyond: vi.fn(),
  finishPicking: vi.fn(),
  moveMovieNight: vi.fn(),
  rateViewing: vi.fn(),
  sayCantMakeIt: vi.fn(),
  sayWatched: vi.fn(),
  sendMovieNight: vi.fn(),
  settleMovieNight: vi.fn(),
  streamMovieNightEvents: vi.fn(),
  suggestMovieNightFilm: vi.fn(),
}))
const auth = vi.hoisted(() => ({ id: '11111111-1111-4111-8111-111111111111', displayName: 'Craig' }))

vi.mock('@/lib/movie-night-api', () => mocks)
vi.mock('@/lib/api', async (original) => {
  const { ApiError, RATING_STEPS } = await original<typeof import('@/lib/api')>()
  return { ...mocks, ApiError, RATING_STEPS, posterUrl: (path: string | null) => path ?? '/placeholder-poster.svg' }
})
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

const SESSION_ID = '3f2504e0-4f89-41d3-9a0c-0305e82c3401'
const OTHER_NIGHT = '3f2504e0-4f89-41d3-9a0c-0305e82c3499'
const MOVIE_ID = '3f2504e0-4f89-41d3-9a0c-0305e82c3402'
const SUGGESTION_ID = '9f1d2a6c-4c1e-4f6a-9d3b-8a2c7e5b1f04'
const PICKED_ID = '9f1d2a6c-4c1e-4f6a-9d3b-8a2c7e5b1f05'
const NEW_ID = '9f1d2a6c-4c1e-4f6a-9d3b-8a2c7e5b1f06'

const yesterday = () => new Date(Date.parse(londonDate()) - 86_400_000).toISOString().slice(0, 10)

/** A live stream that stays open and says nothing, as a quiet night's does. */
async function* quiet() {
  await new Promise(() => undefined)
  yield* []
}

const NIGHT = {
  id: SESSION_ID,
  status: 'open',
  filters: {},
  inviteToken: 'long-private-invite-token',
  invitePath: '/movie-night/join/long-private-invite-token',
  participantCount: 1,
  plannedStart: null as string | null,
  createdAt: new Date().toISOString(),
  endedAt: null as string | null,
  people: [{ id: CRAIG, displayName: 'Craig', invited: false, added: 1, lastSeen: '2026-11-11T19:58:00Z', choosingNow: true }],
  invitable: [{ id: MARK, displayName: 'Mark' }],
  match: null as unknown,
}
const MARK_IN = { id: MARK, displayName: 'Mark', invited: true, added: 3, lastSeen: '2026-11-11T19:59:00Z', choosingNow: true }
const WITH_MARK = { ...NIGHT, participantCount: 2, people: [...NIGHT.people, MARK_IN], invitable: [] }

const RED_SHOES = {
  suggestionId: SUGGESTION_ID,
  movieId: MOVIE_ID as string | null,
  tmdbId: null as number | null,
  title: 'The Red Shoes',
  year: 1948,
  posterPath: null,
  overview: 'A ballerina is torn between art and life.',
  runtimeMinutes: 135 as number | null,
  genres: ['Drama'],
  cast: ['Moira Shearer'],
  suggestedBy: null as string | null,
  suggestedById: null as string | null,
  streamingOn: [] as string[],
  watchedBy: [] as { personName: string; watchedAt: string }[],
  myVote: null as boolean | null,
}
/** Mark's idea, which Craig has picked: a film nobody owns. The API puts ideas first. */
const CARD_PLAYER = {
  ...RED_SHOES,
  suggestionId: PICKED_ID,
  movieId: null,
  tmdbId: 11050,
  title: 'The Card Player',
  suggestedBy: 'Mark',
  suggestedById: MARK,
  streamingOn: ['MUBI'],
  watchedBy: [{ personName: 'Mark', watchedAt: '2026-08-14' }],
  myVote: true,
}
const LIST = { items: [CARD_PLAYER, RED_SHOES], total: 2, addedId: null as string | null }

const MATCH = {
  movieId: MOVIE_ID, title: 'The Exorcist', year: 1973, posterPath: '/exorcist.jpg', runtimeMinutes: 122,
  places: [{ location: 'Lounge', section: 'Lounge', shelf: 'Left' }], loggedAt: null as string | null,
}

const lucky = (id: string, title: string) => ({
  id, title, year: 1994, posterPath: null, runtimeMinutes: 100, lastWatchedAt: null,
  locations: [{ section: 'Front', shelf: '2nd', label: 'Front 2nd' }],
})

function renderPage() {
  const client = new QueryClient({
    defaultOptions: { queries: { retry: false }, mutations: { retry: false } },
  })
  const page = () => (
    <QueryClientProvider client={client}>
      <MemoryRouter initialEntries={[`/movie-night/${SESSION_ID}`]}>
        <Link to={`/movie-night/${OTHER_NIGHT}`}>Another night</Link>
        <Routes>
          <Route path="/movie-night/:id" element={<MovieNightSessionPage />} />
        </Routes>
      </MemoryRouter>
    </QueryClientProvider>
  )
  const view = render(page())
  return { client, again: () => view.rerender(page()) }
}

const films = async () => within(await screen.findByRole('list', { name: 'Films to pick from' }))
const pickOf = (title: string) => screen.findByRole('button', { name: `Pick ${title}` })

/** Open "Add a film", with the film it deals as it opens. */
async function openAdd() {
  fireEvent.click(await screen.findByRole('button', { name: 'Add a film' }))
  return within(await screen.findByRole('dialog', { name: 'Add a film' }))
}

async function searchFor(sheet: Awaited<ReturnType<typeof openAdd>>, value: string) {
  fireEvent.change(sheet.getByRole('combobox', { name: 'Search for a film to add' }), { target: { value } })
  await act(async () => { await new Promise((resolve) => setTimeout(resolve, 300)) })
}

beforeEach(() => {
  auth.id = CRAIG
  auth.displayName = 'Craig'
  mocks.fetchMovieNight.mockReset().mockResolvedValue(NIGHT)
  mocks.fetchMovieNightCandidates.mockReset().mockResolvedValue(LIST)
  mocks.castMovieNightVote.mockReset().mockResolvedValue({ recorded: true, match: null })
  mocks.dealLuckyFilm.mockReset().mockResolvedValue({ film: lucky('a', 'First film') })
  mocks.fetchSearch.mockReset().mockResolvedValue({ items: [], total: 0 })
  mocks.fetchSearchBeyond.mockReset().mockResolvedValue({ query: '', items: [], unavailable: false })
  for (const call of [mocks.endMovieNight, mocks.finishPicking, mocks.moveMovieNight, mocks.rateViewing, mocks.sayCantMakeIt, mocks.sayWatched, mocks.settleMovieNight]) call.mockReset()
  mocks.sendMovieNight.mockReset().mockResolvedValue({ ...WITH_MARK, people: [NIGHT.people[0], { ...MARK_IN, added: 0, lastSeen: null, choosingNow: false }] })
  mocks.suggestMovieNightFilm.mockReset()
  mocks.streamMovieNightEvents.mockReset().mockImplementation(() => quiet())
})

afterEach(() => {
  cleanup()
  vi.useRealTimers()
  vi.restoreAllMocks()
  vi.unstubAllGlobals()
})

describe('MovieNightSessionPage — films first (AL2, #422)', () => {
  it('opens on its films in one list, each with one Pick, under who is in and one line of what to do', async () => {
    mocks.fetchMovieNight.mockResolvedValue({ ...WITH_MARK, filters: { underTwoHours: true, genre: 'Horror' } })
    renderPage()

    const list = await films()
    expect(screen.getByRole('heading', { level: 1 }).textContent).toBe('Tonight with Mark')
    // In the API's order, which is everyone's: people's ideas, then the films the night dealt.
    expect(list.getAllByRole('button', { name: /^Pick(ed)? / }).map((button) => button.textContent)).toEqual([
      'Picked The Card Player', 'Pick The Red Shoes',
    ])
    expect(screen.getByText(/^One horror film from the shelf, under two hours\. Pick every one you’d happily watch\. Picks stay private until you match\.$/)).not.toBeNull()
    // Searching, asking somebody and Feeling lucky are each a tap away, not above the films.
    expect(screen.queryByRole('combobox')).toBeNull()
    expect(screen.queryByRole('dialog')).toBeNull()
    expect(mocks.dealLuckyFilm).not.toHaveBeenCalled()
  })

  it('says whose idea each film is, and why the night dealt the rest (AE10)', async () => {
    const people = [
      { personId: CRAIG, personName: 'Craig', lastWatchedAt: '2020-10-31', personalRating: 5 },
      { personId: MARK, personName: 'Mark', lastWatchedAt: null, personalRating: null },
    ]
    mocks.fetchMovieNightCandidates.mockResolvedValue({
      items: [
        { ...RED_SHOES, suggestionId: NEW_ID, title: 'Heat', suggestedBy: 'Craig', suggestedById: CRAIG },
        CARD_PLAYER,
        { ...RED_SHOES, dealtAs: 'worthARewatch', people },
        { ...RED_SHOES, suggestionId: 'x', title: 'Alien', dealtAs: 'inNeitherDiary', people: people.map((p) => ({ ...p, lastWatchedAt: null, personalRating: null })) },
      ],
      total: 4,
    })
    renderPage()

    const list = await films()
    expect(list.getByText('Your idea')).not.toBeNull()
    expect(list.getByText('Mark’s idea · on MUBI')).not.toBeNull()
    expect(list.getByText('Worth a rewatch · Craig 5/5')).not.toBeNull()
    expect(list.getByText('In nobody’s diary')).not.toBeNull()
  })

  it('renders a failed read as an error rather than an empty list', async () => {
    mocks.fetchMovieNightCandidates.mockRejectedValue(new Error('The film service is unavailable.'))
    renderPage()

    expect(await screen.findByText('The film service is unavailable.')).not.toBeNull()
    expect(screen.queryByText('No films yet')).toBeNull()
  })

  it('has no deck: no "Start swiping", no Skip, no "N of M" count (#228), and no arrow-key picks', async () => {
    renderPage()
    await films()

    expect(screen.queryByRole('button', { name: /Start swiping/ })).toBeNull()
    expect(screen.queryByRole('button', { name: 'Skip' })).toBeNull()
    expect(screen.queryByText(/^\d+ of \d+$/)).toBeNull()
    fireEvent.keyDown(window, { key: 'ArrowRight' })
    expect(mocks.castMovieNightVote).not.toHaveBeenCalled()
  })

  it('shows an ended night read-only: nothing to pick, add or ask', async () => {
    mocks.fetchMovieNight.mockResolvedValue({ ...WITH_MARK, status: 'ended', createdAt: '2026-09-23T18:00:00Z', endedAt: '2026-09-23T22:00:00Z' })
    renderPage()

    expect((await pickOf('The Red Shoes') as HTMLButtonElement).disabled).toBe(true)
    expect(screen.getByText('Movie night · this one has ended')).not.toBeNull()
    expect(screen.queryByRole('button', { name: 'Add a film' })).toBeNull()
    expect(screen.queryByRole('button', { name: /^Ask/ })).toBeNull()
  })
})

describe('MovieNightSessionPage — picking', () => {
  it('picks a film the moment it is tapped, and takes it back with Picked', async () => {
    let answer!: (value: unknown) => void
    mocks.castMovieNightVote.mockImplementationOnce(() => new Promise((resolve) => { answer = resolve }))
    renderPage()
    fireEvent.click(await pickOf('The Red Shoes'))

    // Shown before the API has answered.
    const picked = await screen.findByRole('button', { name: 'Picked The Red Shoes' })
    expect(picked.getAttribute('aria-pressed')).toBe('true')
    expect(within(screen.getByRole('list', { name: 'Who’s in' })).getByText('2 picked')).not.toBeNull()
    await waitFor(() => expect(mocks.castMovieNightVote).toHaveBeenCalledWith(SESSION_ID, SUGGESTION_ID, true))
    answer({ recorded: true, match: null })

    // The API replaces a pick (`record_vote`), so taking it back is a vote of false.
    fireEvent.click(picked)
    await waitFor(() => expect(mocks.castMovieNightVote).toHaveBeenLastCalledWith(SESSION_ID, SUGGESTION_ID, false))
    expect((await pickOf('The Red Shoes')).getAttribute('aria-pressed')).toBe('false')
    expect(mocks.castMovieNightVote).toHaveBeenCalledTimes(2)
  })

  it('sends picks one at a time, in the order they were tapped', async () => {
    const answers: ((value: unknown) => void)[] = []
    mocks.castMovieNightVote.mockImplementation(() => new Promise((resolve) => { answers.push(resolve) }))
    renderPage()
    fireEvent.click(await pickOf('The Red Shoes'))
    fireEvent.click(await screen.findByRole('button', { name: 'Picked The Red Shoes' }))
    await pickOf('The Red Shoes')

    await waitFor(() => expect(mocks.castMovieNightVote).toHaveBeenCalledTimes(1))
    answers[0]({ recorded: true, match: null })
    await waitFor(() => expect(mocks.castMovieNightVote).toHaveBeenCalledTimes(2))
    // The first answer does not undo the second tap on the screen.
    expect(screen.getByRole('button', { name: 'Pick The Red Shoes' }).getAttribute('aria-pressed')).toBe('false')
    answers[1]({ recorded: true, match: null })
    await waitFor(() => expect(mocks.castMovieNightVote.mock.calls.map((call) => call[2] as boolean)).toEqual([true, false]))
    expect(screen.getByRole('button', { name: 'Pick The Red Shoes' })).not.toBeNull()
  })

  it('keeps a pick when a list read before it arrives after it', async () => {
    let late!: (value: unknown) => void
    const { client } = renderPage()
    await pickOf('The Red Shoes')
    mocks.fetchMovieNightCandidates
      .mockImplementationOnce(() => new Promise((resolve) => { late = resolve }))
      .mockResolvedValue({ ...LIST, items: [CARD_PLAYER, { ...RED_SHOES, myVote: true }] })
    void client.invalidateQueries({ queryKey: ['movie-night-candidates', SESSION_ID] })

    fireEvent.click(await pickOf('The Red Shoes'))
    await waitFor(() => expect(mocks.fetchMovieNightCandidates).toHaveBeenCalledTimes(3))
    late(LIST)
    await act(async () => { await new Promise((resolve) => setTimeout(resolve, 20)) })

    expect(screen.getByRole('button', { name: 'Picked The Red Shoes' })).not.toBeNull()
  })

  it('says beside the button when a pick is not saved, and leaves the film as it was', async () => {
    mocks.castMovieNightVote.mockRejectedValueOnce(new Error('The vote service is unavailable.'))
    renderPage()
    fireEvent.click(await pickOf('The Red Shoes'))

    const alert = await screen.findByRole('alert')
    expect(alert.textContent).toBe('The vote service is unavailable.')
    // In the bar that stays on the screen, not at the foot of the page where it used to be.
    expect(alert.parentElement?.contains(screen.getByRole('button', { name: 'Add a film' }))).toBe(true)
    expect((await pickOf('The Red Shoes')).getAttribute('aria-pressed')).toBe('false')
  })

  it("keeps the other person's picks hidden when one arrives live (#157)", async () => {
    // The stream says only that *a* pick happened. Nothing on the list may move for it.
    mocks.streamMovieNightEvents.mockImplementation(async function* () {
      yield { kind: 'vote', suggestionId: SUGGESTION_ID }
      yield* quiet()
    })
    renderPage()
    await pickOf('The Red Shoes')
    await waitFor(() => expect(mocks.fetchMovieNight.mock.calls.length).toBeGreaterThan(1))

    expect(screen.getByRole('button', { name: 'Pick The Red Shoes' }).getAttribute('aria-pressed')).toBe('false')
    expect(mocks.fetchMovieNightCandidates).toHaveBeenCalledTimes(1)
  })
})

describe('MovieNightSessionPage — a film’s details, in its row (#228)', () => {
  it('opens them when the film is tapped, which is not a pick', async () => {
    renderPage()
    const film = await screen.findByRole('button', { name: /The Red Shoes/, expanded: false })
    expect(screen.queryByText('A ballerina is torn between art and life.')).toBeNull()

    fireEvent.click(film)

    expect(film.getAttribute('aria-expanded')).toBe('true')
    const details = within(document.getElementById(film.getAttribute('aria-controls') ?? '') as HTMLElement)
    expect(details.getByText('A ballerina is torn between art and life.')).not.toBeNull()
    expect(details.getByText('2h 15m · Drama')).not.toBeNull()
    expect(details.getByText('Moira Shearer')).not.toBeNull()
    expect(details.getByRole('link', { name: 'Open its page' }).getAttribute('href')).toBe(`/movies/${MOVIE_ID}`)
    expect(mocks.castMovieNightVote).not.toHaveBeenCalled()
  })

  it('says who else has seen a film, when, and where it streams', async () => {
    renderPage()
    fireEvent.click(await screen.findByRole('button', { name: /The Card Player/, expanded: false }))

    expect(await screen.findByText(/Mark saw this on/)).not.toBeNull()
    expect(screen.getByText('MUBI', { exact: false, selector: 'p' })).not.toBeNull()
    expect(screen.getByRole('link', { name: 'Open its page' }).getAttribute('href')).toBe('/films/tmdb/11050')
  })

  it('shows both people’s own watch and rating, shelf first, IMDb and a Letterboxd link', async () => {
    mocks.fetchMovieNightCandidates.mockResolvedValue({ items: [{
      ...RED_SHOES,
      people: [
        { personId: CRAIG, personName: 'Craig', lastWatchedAt: '2026-10-20', personalRating: 4.5 },
        { personId: MARK, personName: 'Mark', lastWatchedAt: null, personalRating: null },
      ],
      locations: [{ location: 'Front 2nd shelf', section: 'Front', shelf: '2nd' }],
      imdbId: 'tt0040725', imdbRating: 8.2, imdbVotes: 1234, imdbCheckedAt: '2026-10-25T02:00:00Z',
      streamingOn: ['Should be hidden'],
    }], total: 1 })
    renderPage()
    fireEvent.click(await screen.findByRole('button', { name: /The Red Shoes/, expanded: false }))
    const people = within(screen.getByRole('list', { name: 'Watch history and personal ratings' }))
    expect(people.getByText(/last watched 20 Oct 2026 · 4.5\/5/)).not.toBeNull()
    expect(people.getByText(/no watch logged · not rated/)).not.toBeNull()
    // AE9: a face and name open that person's page; the reader's own opens You.
    expect(people.getByRole('link', { name: /Mark/ }).getAttribute('href')).toBe(`/people/${MARK}`)
    expect(people.getByRole('link', { name: /Craig/ }).getAttribute('href')).toBe('/you')
    expect(screen.getByText('Front 2nd shelf')).not.toBeNull()
    expect(screen.queryByText('Should be hidden', { exact: false })).toBeNull()
    expect(screen.getAllByRole('link', { name: /^IMDb$/ }).map((link) => link.getAttribute('href'))).toContain('https://www.imdb.com/title/tt0040725/')
    expect(screen.getByText(/8.2\/10 · 1234 votes/)).not.toBeNull()
    expect(screen.getByRole('link', { name: 'Letterboxd' }).getAttribute('href')).toBe('https://letterboxd.com/imdb/tt0040725/')
    expect(screen.getByText(/Information courtesy of/)).not.toBeNull()
  })

  it('says when a score and runtime are unavailable and keeps a Letterboxd search link', async () => {
    mocks.fetchMovieNightCandidates.mockResolvedValue({ items: [{ ...RED_SHOES, runtimeMinutes: null }], total: 1 })
    renderPage()
    fireEvent.click(await screen.findByRole('button', { name: /The Red Shoes/, expanded: false }))
    expect(screen.getByText('Runtime unavailable.')).not.toBeNull()
    expect(screen.getByText(/score unavailable/)).not.toBeNull()
    expect(screen.getByRole('link', { name: 'Letterboxd' }).getAttribute('href')).toBe('https://letterboxd.com/search/The%20Red%20Shoes/')
  })
})

describe('MovieNightSessionPage — who’s in', () => {
  it('says how many each has picked and who is choosing now, never which films (AE10, C)', async () => {
    mocks.fetchMovieNight.mockResolvedValue(WITH_MARK)
    renderPage()
    await films()

    const strip = within(screen.getByRole('list', { name: 'Who’s in' }))
    const [you, mark, ask] = strip.getAllByRole('listitem')
    expect(you.textContent).toContain('You')
    expect(you.textContent).toContain('1 picked')
    // You are not told that you are choosing.
    expect(you.textContent).not.toContain('choosing now')
    expect(mark.textContent).toContain('Mark')
    expect(mark.textContent).toContain('3 picked')
    expect(mark.textContent).toContain('choosing now')
    expect(within(ask).getByRole('button', { name: /Ask someone/ })).not.toBeNull()
  })

  it('says when somebody has not opened it', async () => {
    mocks.fetchMovieNight.mockResolvedValue({ ...WITH_MARK, people: [NIGHT.people[0], { ...MARK_IN, added: 0, lastSeen: null, choosingNow: false }] })
    renderPage()
    expect(await screen.findByText('Not opened yet')).not.toBeNull()
    expect(screen.queryByText('choosing now')).toBeNull()
  })

  it('says who the app has told, and opens why not with the link to send (AL3, #422)', async () => {
    const share = vi.fn().mockResolvedValue(undefined)
    vi.stubGlobal('navigator', { ...navigator, share })
    const asked = { invited: true, added: 0, lastSeen: null, choosingNow: false }
    const night = {
      ...NIGHT, participantCount: 3,
      people: [
        ...NIGHT.people,
        { ...asked, id: MARK, displayName: 'Mark', told: { state: 'told', at: new Date().toISOString(), why: null } },
        { ...asked, id: SAM, displayName: 'Sam', told: { state: 'notTold', at: null, why: 'noPhone' } },
      ],
    }
    mocks.fetchMovieNight.mockResolvedValue(night)
    renderPage()
    const strip = within(await screen.findByRole('list', { name: 'Who’s in' }))
    expect(strip.getAllByRole('listitem')[1].textContent).toContain('Told just now')
    expect(strip.queryByRole('button', { name: /Mark/ })).toBeNull()

    fireEvent.click(strip.getByRole('button', { name: /Sam/ }))
    const sheet = within(await screen.findByRole('dialog', { name: 'Sam hasn’t been told' }))
    expect(sheet.getByText('Sam has no phone set up for notifications, so the app can’t reach them. Send the link yourself and they’ll land on this night.')).not.toBeNull()
    fireEvent.click(sheet.getByRole('button', { name: 'Share the link' }))
    await waitFor(() =>
      expect(share).toHaveBeenCalledWith(expect.objectContaining({ url: `${window.location.origin}${NIGHT.invitePath}` })),
    )
    expect(await sheet.findByText('Link shared.')).not.toBeNull()
  })

  it('puts the sheet away once they have opened the night from the link', async () => {
    const sam = { id: SAM, displayName: 'Sam', invited: true, added: 0, lastSeen: null as string | null, choosingNow: false, told: { state: 'held', at: new Date(Date.now() + 3_600_000).toISOString(), why: 'quietHours' } as object | null }
    mocks.fetchMovieNight.mockResolvedValue({ ...NIGHT, participantCount: 2, people: [...NIGHT.people, sam] })
    let say: (event: unknown) => void = () => undefined
    mocks.streamMovieNightEvents.mockImplementation(async function* () {
      for (;;) yield await new Promise((resolve) => { say = resolve })
    })
    renderPage()
    fireEvent.click(await screen.findByRole('button', { name: /Sam.*Held until/ }))
    expect(await screen.findByRole('dialog', { name: 'Sam hasn’t been told yet' })).not.toBeNull()

    mocks.fetchMovieNight.mockResolvedValue({ ...NIGHT, participantCount: 2, people: [...NIGHT.people, { ...sam, lastSeen: new Date().toISOString(), choosingNow: true, told: null }] })
    await act(async () => { say({ kind: 'presence' }) })
    await waitFor(() => expect(screen.queryByRole('dialog')).toBeNull())
    expect(screen.getByText('choosing now')).not.toBeNull()
  })

  it('asks only the people ticked, with nobody ticked to begin with (AJ2, #411)', async () => {
    mocks.fetchMovieNight.mockResolvedValue({ ...NIGHT, invitable: [{ id: MARK, displayName: 'Mark' }, { id: SAM, displayName: 'Sam' }] })
    renderPage()
    fireEvent.click(await screen.findByRole('button', { name: /Ask someone/ }))
    const sheet = within(await screen.findByRole('dialog', { name: 'Ask someone' }))
    expect((sheet.getByRole('button', { name: 'Choose who to ask' }) as HTMLButtonElement).disabled).toBe(true)

    fireEvent.click(sheet.getByRole('checkbox', { name: 'Mark', checked: false }))
    fireEvent.click(sheet.getByRole('button', { name: 'Ask Mark' }))

    await waitFor(() => expect(mocks.sendMovieNight).toHaveBeenCalledWith(SESSION_ID, [MARK]))
    await waitFor(() => expect(screen.queryByRole('dialog')).toBeNull())
    expect(screen.getByRole('heading', { level: 1 }).textContent).toBe('Tonight with Mark')
  })

  it('says why asking failed, and keeps who was chosen', async () => {
    mocks.sendMovieNight.mockRejectedValue(new Error('That movie night has ended'))
    renderPage()
    fireEvent.click(await screen.findByRole('button', { name: /Ask someone/ }))
    const sheet = within(await screen.findByRole('dialog', { name: 'Ask someone' }))
    fireEvent.click(sheet.getByRole('checkbox', { name: 'Mark', checked: false }))
    fireEvent.click(sheet.getByRole('button', { name: 'Ask Mark' }))

    expect((await sheet.findByRole('alert')).textContent).toBe('That movie night has ended')
    expect(sheet.getByRole('button', { name: 'Ask Mark' })).not.toBeNull()
  })

  it('shares the link through the phone’s share sheet, with everyone already in too', async () => {
    const share = vi.fn().mockResolvedValue(undefined)
    vi.stubGlobal('navigator', { ...navigator, share })
    mocks.fetchMovieNight.mockResolvedValue(WITH_MARK)
    renderPage()
    fireEvent.click(await screen.findByRole('button', { name: /Ask someone/ }))
    const sheet = within(await screen.findByRole('dialog', { name: 'Ask someone' }))
    expect(sheet.getByText('Everyone who uses the app is already in this night.')).not.toBeNull()
    fireEvent.click(sheet.getByRole('button', { name: 'Share the link' }))

    await waitFor(() =>
      expect(share).toHaveBeenCalledWith(expect.objectContaining({ url: `${window.location.origin}${NIGHT.invitePath}` })),
    )
    expect(await sheet.findByText('Link shared.')).not.toBeNull()
  })
})

describe('MovieNightSessionPage — a match comes first', () => {
  it('is all there is on the page when a pick completes it', async () => {
    mocks.fetchMovieNight.mockResolvedValue(WITH_MARK)
    mocks.castMovieNightVote.mockResolvedValueOnce({ recorded: true, match: { ...MATCH, title: 'The Red Shoes' } })
    renderPage()
    fireEvent.click(await pickOf('The Red Shoes'))

    const card = within((await screen.findByRole('heading', { level: 1, name: "It's a match" })).closest('[role="status"]') as HTMLElement)
    expect(card.getByText('You and Mark both picked')).not.toBeNull()
    expect(card.getByText('The Red Shoes')).not.toBeNull()
    expect(screen.queryByRole('list', { name: 'Films to pick from' })).toBeNull()
  })

  it('is there when the night is opened, and one line away after Keep picking', async () => {
    mocks.fetchMovieNight.mockResolvedValue({ ...WITH_MARK, people: [...WITH_MARK.people, { ...MARK_IN, id: SAM, displayName: 'Sam' }], match: MATCH })
    renderPage()

    expect(await screen.findByText('You, Mark and Sam all picked')).not.toBeNull()
    expect(screen.queryByRole('list', { name: 'Films to pick from' })).toBeNull()
    fireEvent.click(screen.getByRole('button', { name: 'Keep picking' }))

    await films()
    expect(screen.queryByText("It's a match")).toBeNull()
    fireEvent.click(screen.getByRole('button', { name: /You matched on The Exorcist/ }))
    expect(await screen.findByText("It's a match")).not.toBeNull()
  })

  it('arrives live over whatever was open, and a new one shows after one was set aside', async () => {
    let say!: (event: unknown) => void
    mocks.streamMovieNightEvents.mockImplementation(async function* () {
      for (;;) yield await new Promise((resolve) => { say = resolve })
    })
    mocks.fetchMovieNight.mockResolvedValue({ ...WITH_MARK, match: MATCH })
    renderPage()
    fireEvent.click(await screen.findByRole('button', { name: 'Keep picking' }))
    await openAdd()

    mocks.fetchMovieNight.mockResolvedValue({ ...WITH_MARK, match: { ...MATCH, movieId: null, title: 'The Card Player', year: 2004 } })
    await act(async () => { say({ kind: 'match', title: 'The Card Player', year: 2004, movieId: null }) })

    expect(await screen.findByText("It's a match")).not.toBeNull()
    expect(screen.getByText('The Card Player')).not.toBeNull()
    expect(screen.queryByRole('dialog')).toBeNull()
  })

  it('says which shelf and how long, and does not log a film nobody has watched (AE10, D; AL4)', async () => {
    mocks.fetchMovieNight.mockResolvedValue({ ...WITH_MARK, match: MATCH })
    renderPage()

    const card = within((await screen.findByText("It's a match")).closest('[role="status"]') as HTMLElement)
    expect(card.getByText('1973 · 2h 2m')).not.toBeNull()
    expect(card.getByRole('list', { name: 'Where the disc is' }).textContent).toContain('Lounge')
    expect(screen.queryByRole('button', { name: 'Log it for everyone' })).toBeNull()
  })

  it('says a film nobody owns is not on the shelf (AE10, D)', async () => {
    mocks.fetchMovieNight.mockResolvedValue({ ...WITH_MARK, match: { ...MATCH, movieId: null, title: 'Rented Film', runtimeMinutes: null, places: [] } })
    renderPage()

    expect(await screen.findByText('Not on the shelf')).not.toBeNull()
  })

  it('stays above the films on a night that has ended, with nothing left to pick', async () => {
    mocks.fetchMovieNight.mockResolvedValue({ ...WITH_MARK, status: 'ended', endedAt: '2026-11-11T23:00:00Z', match: MATCH })
    renderPage()

    expect((await screen.findByText('The Exorcist')).tagName).toBe('H2')
    expect(screen.getByText('You and Mark both picked it')).not.toBeNull()
    await films()
    expect(screen.queryByRole('button', { name: 'Keep picking' })).toBeNull()
    // Nobody settled on it, so there is nothing to ask, and a match alone logs nothing (AL5).
    expect(screen.queryByText(/Did you watch/)).toBeNull()
  })
})

describe('MovieNightSessionPage — finishing, dropping out and settling (AL4, #422)', () => {
  const IN = { isIn: true, doneAt: null as string | null, cantMakeIt: false, told: null as object | null }
  const YOU_IN = { ...NIGHT.people[0], ...IN }
  const MARK_HERE = { ...MARK_IN, ...IN }
  const SAM_ASKED = { ...MARK_IN, ...IN, id: SAM, displayName: 'Sam', added: 0, lastSeen: null, choosingNow: false, isIn: false }
  const DONE_AT = '2026-11-11T20:05:00Z'
  const OPEN = {
    ...NIGHT, startedById: CRAIG, participantCount: 3, people: [YOU_IN, MARK_HERE, SAM_ASKED], invitable: [],
    matches: [] as object[], closest: null as object[] | null, settled: null as object | null, lapsed: [] as string[],
  }
  const YOU_DONE = { ...OPEN, people: [{ ...YOU_IN, doneAt: DONE_AT }, MARK_HERE, SAM_ASKED] }
  const EXORCIST = { ...MATCH, suggestionId: 'exorcist' }
  const HEAT = { ...MATCH, suggestionId: 'heat', movieId: 'heat', title: 'Heat', year: 1995 }
  const SETTLED = { ...OPEN, match: EXORCIST, matches: [], settled: { film: EXORCIST, at: DONE_AT, by: { id: CRAIG, displayName: 'Craig' } } }
  const BOTH = [{ id: CRAIG, displayName: 'Craig' }, { id: MARK, displayName: 'Mark' }]
  /** The morning after, before anybody has said (AL5). */
  const UNANSWERED = { day: yesterday(), asked: true, justYou: false, you: null as boolean | null, canUndo: false, by: [] as object[], viewing: null as object | null }
  const OVER = { ...SETTLED, status: 'ended', endedAt: new Date().toISOString(), people: [YOU_IN, MARK_HERE], watched: UNANSWERED as object }
  const focused = () => document.activeElement?.textContent
  const button = (name: string | RegExp) => screen.getByRole('button', { name })
  /** The live stream, and a way to say that something happened. */
  function live() {
    let say: (event: unknown) => void = () => undefined
    mocks.streamMovieNightEvents.mockImplementation(async function* () {
      for (;;) yield await new Promise((resolve) => { say = resolve })
    })
    return async (kind: string, night: object) => {
      mocks.fetchMovieNight.mockResolvedValue(night)
      await act(async () => { say({ kind, sessionId: SESSION_ID }) })
    }
  }

  it('finishes after the picks it is about, then says so, what you picked and who is still choosing', async () => {
    let answer!: (value: unknown) => void
    mocks.fetchMovieNight.mockResolvedValue(OPEN)
    mocks.castMovieNightVote.mockImplementationOnce(() => new Promise((resolve) => { answer = resolve }))
    mocks.finishPicking.mockResolvedValue(YOU_DONE)
    renderPage()
    fireEvent.click(await pickOf('The Red Shoes'))
    fireEvent.click(await screen.findByRole('button', { name: 'I’m done 2 picked' }))
    await act(async () => { await new Promise((resolve) => setTimeout(resolve, 20)) })
    expect(mocks.finishPicking).not.toHaveBeenCalled()
    answer({ recorded: true, match: null })

    expect(await screen.findByRole('heading', { level: 1, name: 'That’s you done' })).not.toBeNull()
    expect(mocks.finishPicking).toHaveBeenCalledWith(SESSION_ID, true)
    expect(focused()).toBe('That’s you done')
    expect(screen.getByText('You picked 2. You’ll be told the moment there’s a match.')).not.toBeNull()
    expect(screen.getByText('Mark is still choosing.')).not.toBeNull()
    expect(within(screen.getByRole('list', { name: 'Your picks' })).getAllByRole('listitem').map((row) => row.textContent)).toEqual([
      expect.stringContaining('The Card Player'), expect.stringContaining('The Red Shoes'),
    ])
    // Nobody waits for Sam, who has not opened it: the link may reach them.
    expect(screen.getByText('Sam hasn’t opened it yet.')).not.toBeNull()
    expect(button('Share the link')).not.toBeNull()
    expect(screen.queryByRole('button', { name: /Don’t wait/ })).toBeNull()

    mocks.finishPicking.mockResolvedValue(OPEN)
    fireEvent.click(button('Pick more'))
    await films()
    expect(mocks.finishPicking).toHaveBeenLastCalledWith(SESSION_ID, false)
  })

  it('need not wait for somebody who started picking and wandered off', async () => {
    const away = { ...MARK_HERE, choosingNow: false }
    mocks.fetchMovieNight.mockResolvedValue({ ...YOU_DONE, people: [YOU_DONE.people[0], away] })
    mocks.finishPicking.mockResolvedValue({ ...YOU_DONE, people: [YOU_DONE.people[0], { ...away, doneAt: DONE_AT }], closest: [] })
    renderPage()
    expect(await screen.findByText(/^Mark was last here at 19:59 and hasn’t finished picking\.$/)).not.toBeNull()
    fireEvent.click(button('Don’t wait for Mark'))

    expect(await screen.findByRole('heading', { level: 1, name: 'No match yet' })).not.toBeNull()
    expect(mocks.finishPicking).toHaveBeenCalledWith(SESSION_ID, true, MARK)
    expect(screen.getByText('Everyone’s done, and nobody picked a film.')).not.toBeNull()
  })

  it('shows a film added since you finished, to pick where it is', async () => {
    mocks.fetchMovieNight.mockResolvedValue(YOU_DONE)
    mocks.fetchMovieNightCandidates.mockResolvedValue({ ...LIST, items: [{ ...RED_SHOES, suggestedBy: 'Mark', suggestedById: MARK, suggestedAt: '2026-11-11T20:06:00Z' }, CARD_PLAYER] })
    renderPage()
    const since = within(await screen.findByRole('list', { name: 'Added since you finished' }))
    fireEvent.click(since.getByRole('button', { name: 'Pick The Red Shoes' }))
    await waitFor(() => expect(mocks.castMovieNightVote).toHaveBeenCalledWith(SESSION_ID, SUGGESTION_ID, true))
    // Still finished: nobody is kept waiting again for it.
    expect(screen.getByRole('heading', { level: 1, name: 'That’s you done' })).not.toBeNull()
    expect(mocks.finishPicking).not.toHaveBeenCalled()
  })

  it('tells somebody who was asked who wants a film and how it works, with no as easy to say as done', async () => {
    mocks.fetchMovieNight.mockResolvedValue({ ...OPEN, startedById: MARK })
    mocks.sayCantMakeIt.mockResolvedValueOnce({ ...OPEN, startedById: MARK, people: [{ ...YOU_IN, isIn: false, cantMakeIt: true }, MARK_HERE] }).mockResolvedValueOnce({ ...OPEN, startedById: MARK })
    renderPage()
    await films()
    expect(screen.getByRole('heading', { level: 1 }).textContent).toBe('Mark wants a film for tonight')
    expect(screen.getByText('Pick every film you’d happily watch. When you all pick the same one, that’s tonight’s film. Picks stay private until then.')).not.toBeNull()
    expect(button(/^I’m done/).parentElement?.contains(button('Can’t make it'))).toBe(true)
    expect(button('Add a film')).not.toBeNull()

    fireEvent.click(button('Can’t make it'))
    expect(await screen.findByRole('heading', { level: 1, name: 'You can’t make it tonight' })).not.toBeNull()
    expect(mocks.sayCantMakeIt).toHaveBeenLastCalledWith(SESSION_ID, true)
    expect(screen.queryByRole('list', { name: 'Films to pick from' })).toBeNull()
    expect(within(screen.getByRole('list', { name: 'Who’s in' })).getByText('Can’t make it')).not.toBeNull()

    fireEvent.click(button('I can make it after all'))
    await films()
    expect(mocks.sayCantMakeIt).toHaveBeenLastCalledWith(SESSION_ID, false)
  })

  it('shows the others who has finished and who can’t make it, and never as not told', async () => {
    const out = { ...SAM_ASKED, cantMakeIt: true, told: { state: 'notTold', at: null, why: 'noPhone' } }
    mocks.fetchMovieNight.mockResolvedValue({ ...OPEN, people: [YOU_IN, { ...MARK_HERE, choosingNow: false, doneAt: DONE_AT }, out] })
    renderPage()
    const [, mark, sam] = within(await screen.findByRole('list', { name: 'Who’s in' })).getAllByRole('listitem')
    expect(mark.textContent).toContain('3 pickeddone')
    expect(sam.textContent).toContain('Can’t make it')
    expect(within(sam).queryByRole('button')).toBeNull()
    expect(screen.getByRole('heading', { level: 1 }).textContent).toBe('Tonight with Mark')
  })

  it('lists every film agreed on, and settles on the one that is showing', async () => {
    const event = live()
    mocks.fetchMovieNight.mockResolvedValue({ ...OPEN, match: EXORCIST, matches: [EXORCIST, HEAT] })
    mocks.settleMovieNight.mockResolvedValue({ ...SETTLED, settled: { ...SETTLED.settled, film: HEAT } })
    renderPage()
    expect(await screen.findByText('You and Mark both picked')).not.toBeNull()
    expect(screen.getByText('Sam hasn’t opened it yet.')).not.toBeNull()
    fireEvent.click(within(screen.getByRole('list', { name: 'You agreed on this too' })).getByRole('button', { name: 'Show Heat' }))

    // Another agreed on meanwhile joins the others: the button is still about Heat.
    await event('match', { ...OPEN, match: { ...MATCH, suggestionId: 'new', title: 'Alien' }, matches: [{ ...MATCH, suggestionId: 'new', title: 'Alien' }, EXORCIST, HEAT] })
    expect(await screen.findByRole('button', { name: 'Show Alien' })).not.toBeNull()
    expect(within(screen.getByRole('list', { name: 'You agreed on these too' })).getAllByRole('button').map((one) => one.textContent)).toEqual(['Show Alien', 'Show The Exorcist'])
    fireEvent.click(button('Watch this tonight'))

    expect(await screen.findByRole('heading', { level: 1, name: 'Tonight’s film' })).not.toBeNull()
    expect(mocks.settleMovieNight).toHaveBeenCalledWith(SESSION_ID, 'heat')
    expect(screen.getByRole('heading', { level: 2, name: 'Heat' })).not.toBeNull()
  })

  it('is not finished once you keep picking, and finishing brings the match back', async () => {
    const both = { match: EXORCIST, matches: [EXORCIST, HEAT] }
    mocks.fetchMovieNight.mockResolvedValue({ ...YOU_DONE, ...both })
    mocks.finishPicking.mockImplementation((_, done: boolean) => Promise.resolve({ ...(done ? YOU_DONE : OPEN), ...both }))
    renderPage()
    // The line back to it names the film that was showing, and so does the match once it is back.
    const showing = () => within(screen.getByText("It's a match").closest('[role="status"]') as HTMLElement)
    fireEvent.click(await screen.findByRole('button', { name: 'Show Heat' }))
    fireEvent.click(button('Keep picking'))
    await films()
    await waitFor(() => expect(mocks.finishPicking).toHaveBeenCalledWith(SESSION_ID, false))
    fireEvent.click(button(/You matched on Heat and 1 more/))
    expect(showing().getByText('Heat')).not.toBeNull()
    fireEvent.click(button('Keep picking'))
    await films()

    fireEvent.click(button(/^I’m done/))
    expect(await screen.findByText("It's a match")).not.toBeNull()
    expect(showing().getByText('Heat')).not.toBeNull()
    await waitFor(() => expect(mocks.finishPicking).toHaveBeenLastCalledWith(SESSION_ID, true))
  })

  it('does not promise to tell somebody whose phone gets no notifications', async () => {
    mocks.fetchMovieNight.mockResolvedValue({ ...YOU_DONE, notToldBecause: 'noPhone' })
    renderPage()
    expect(await screen.findByText(/^You picked 1\. Your phone isn’t getting notifications, so look back here for a match\./)).not.toBeNull()
    expect(screen.getByRole('link', { name: 'Turn them on' }).getAttribute('href')).toBe('/settings?tab=notifications')
    expect(screen.queryByText(/You’ll be told/)).toBeNull()
  })

  it('says to look back in your quiet hours, and has nothing to turn on (#429)', async () => {
    mocks.fetchMovieNight.mockResolvedValue({ ...YOU_DONE, notToldBecause: 'quietHours' })
    renderPage()
    expect(await screen.findByText('You picked 1. It’s your quiet hours, so look back here for a match.')).not.toBeNull()
    expect(screen.queryByRole('link', { name: 'Turn them on' })).toBeNull()
  })

  it('moves on when somebody else settles it, puts away what was open, and starts at the top', async () => {
    const event = live()
    mocks.fetchMovieNight.mockResolvedValue(OPEN)
    renderPage()
    await openAdd()
    await event('settled', { ...SETTLED, settled: { ...SETTLED.settled, by: { id: MARK, displayName: 'Mark' } } })

    expect(await screen.findByRole('heading', { level: 1, name: 'Tonight’s film' })).not.toBeNull()
    expect(screen.queryByRole('dialog')).toBeNull()
    expect(focused()).toBe('Tonight’s film')
    expect(screen.getByText('Mark settled on it. Picking is closed, and tomorrow the app asks if you watched it.')).not.toBeNull()
  })

  it('says what is on, who is in and who does not know, and can be undone', async () => {
    const people = [YOU_IN, { ...MARK_HERE, told: { state: 'told', at: DONE_AT, why: null } }, { ...SAM_ASKED, told: { state: 'notTold', at: null, why: 'noPhone' } }]
    mocks.fetchMovieNight.mockResolvedValue({ ...SETTLED, people })
    mocks.settleMovieNight.mockResolvedValue({ ...OPEN, match: EXORCIST, matches: [EXORCIST] })
    renderPage()
    expect(await screen.findByRole('heading', { level: 2, name: 'The Exorcist' })).not.toBeNull()
    expect(screen.getByRole('link', { name: 'About the film' }).getAttribute('href')).toBe(`/movies/${MOVIE_ID}`)
    expect(screen.getByRole('list', { name: 'Where the disc is' }).textContent).toContain('Lounge')
    const who = within(screen.getByRole('region', { name: 'Who’s in' }))
    expect(who.getAllByRole('listitem').map((row) => row.textContent?.replace(/^./, ''))).toEqual(['YouIn', 'MarkIn', 'SamNot told yet'])
    expect(who.getByText(/^Sam has no phone set up for notifications/)).not.toBeNull()
    expect(who.getByRole('button', { name: 'Share the link' })).not.toBeNull()
    expect(who.getByText('Mark has been told. Picking is closed, and tomorrow the app asks if you watched it.')).not.toBeNull()
    // Nothing is logged from here: it has not been watched yet (AL5).
    expect(screen.queryByRole('button', { name: /[Ll]og it/ })).toBeNull()

    fireEvent.click(button('Choose another film'))
    expect(await screen.findByText("It's a match")).not.toBeNull()
    expect(mocks.settleMovieNight).toHaveBeenCalledWith(SESSION_ID, null)
  })

  it('says a film an older version of the app logged that evening, which can be taken back (AL5)', async () => {
    const logged = { ...SETTLED, settled: { ...SETTLED.settled, film: { ...EXORCIST, loggedAt: '2026-11-11T22:10:00Z' } }, watched: { ...UNANSWERED, asked: false, you: true, canUndo: true, by: BOTH, viewing: { id: 'v', rating: null } } }
    mocks.fetchMovieNight.mockResolvedValue(logged)
    mocks.sayWatched.mockResolvedValue(SETTLED)
    renderPage()
    expect(await screen.findByText('Logged for you and Mark')).not.toBeNull()
    expect(screen.queryByRole('button', { name: 'Choose another film' })).toBeNull()

    fireEvent.click(button('Undo'))
    expect(await screen.findByRole('button', { name: 'Choose another film' })).not.toBeNull()
    expect(mocks.sayWatched).toHaveBeenCalledWith(SESSION_ID, null, true, null)
  })

  it('shows what came closest once everyone is done, with who picked each, and settles on one', async () => {
    mocks.fetchMovieNight.mockResolvedValue({
      ...YOU_DONE,
      closest: [
        { film: HEAT, pickedBy: [{ id: CRAIG, displayName: 'Craig' }] },
        { film: EXORCIST, pickedBy: [{ id: MARK, displayName: 'Mark' }] },
      ],
    })
    mocks.settleMovieNight.mockResolvedValue(SETTLED)
    renderPage()
    const closest = within(await screen.findByRole('list', { name: 'The films that came closest' }))
    expect(closest.getAllByRole('listitem').map((row) => row.textContent)).toEqual([
      expect.stringMatching(/^Heat.*You picked it/), expect.stringMatching(/^The Exorcist.*Mark picked it/),
    ])
    fireEvent.click(closest.getByRole('button', { name: 'Watch this tonight: The Exorcist' }))

    expect(await screen.findByRole('heading', { level: 1, name: 'Tonight’s film' })).not.toBeNull()
    expect(mocks.settleMovieNight).toHaveBeenCalledWith(SESSION_ID, 'exorcist')
  })

  it('says when a film they agreed on no longer is, and why', async () => {
    mocks.fetchMovieNight.mockResolvedValue({ ...OPEN, lapsed: ['Heat'] })
    renderPage()
    expect(await screen.findByText('Heat isn’t a match any more: not everyone who’s in has picked it.')).not.toBeNull()
  })

  it('says why a change was refused, and shows the night as it now is', async () => {
    mocks.fetchMovieNight.mockResolvedValueOnce({ ...OPEN, match: EXORCIST, matches: [EXORCIST, HEAT] }).mockResolvedValue({ ...SETTLED, settled: { ...SETTLED.settled, film: HEAT, by: { id: MARK, displayName: 'Mark' } } })
    mocks.settleMovieNight.mockRejectedValue(new Error('Somebody has just settled on Heat'))
    renderPage()
    fireEvent.click(await screen.findByRole('button', { name: 'Watch this tonight' }))

    // The words may be drawn just after the night they are about, so each is waited for.
    expect(await screen.findByRole('heading', { level: 2, name: 'Heat' })).not.toBeNull()
    expect((await screen.findByRole('alert')).textContent).toBe('Somebody has just settled on Heat')
  })

  it('keeps the film above the list of a night that is over, with nothing to ask that evening', async () => {
    mocks.fetchMovieNight.mockResolvedValue({ ...SETTLED, status: 'ended', endedAt: '2026-11-12T11:00:00Z' })
    renderPage()
    expect((await screen.findByText('The Exorcist')).tagName).toBe('H2')
    expect(screen.getByText('Movie night · this one has ended')).not.toBeNull()
    await films()
    expect(screen.queryByText(/Did you watch/)).toBeNull()
    expect(screen.queryByRole('button', { name: /[Ll]og it/ })).toBeNull()
  })

  it('names the day of a planned night wherever it would say tonight', async () => {
    const planned = { plannedStart: new Date(Date.now() + 7 * 86_400_000).toISOString(), match: EXORCIST, matches: [EXORCIST] }
    mocks.fetchMovieNight.mockResolvedValue({ ...OPEN, ...planned })
    renderPage()
    expect(await screen.findByRole('button', { name: /^Watch this on \w{3} \d{1,2} \w{3}/ })).not.toBeNull()
  })

  describe('a night nobody settled, the morning after (AO1, #434)', () => {
    const choice = (film: typeof HEAT) => ({ suggestionId: film.suggestionId, movieId: film.movieId, title: film.title, posterPath: film.posterPath })
    const UNSETTLED = { ...OVER, match: EXORCIST, settled: null, watched: { ...UNANSWERED, choices: [choice(EXORCIST), choice(HEAT)], byRule: false } }

    it('asks which film it was above the list, and says which', async () => {
      mocks.fetchMovieNight.mockResolvedValue(UNSETTLED)
      mocks.sayWatched.mockResolvedValue({ ...OVER, match: HEAT, settled: { film: HEAT, at: DONE_AT, by: { id: CRAIG, displayName: 'Craig' } }, watched: { ...UNANSWERED, asked: false, you: true, canUndo: true, by: BOTH } })
      renderPage()
      expect((await screen.findByText('Did you watch one of these last night?')).tagName).toBe('H2')
      fireEvent.click(button('Heat'))
      fireEvent.click(button('Yes, log it for us both'))

      expect(await screen.findByText('Logged for you and Mark')).not.toBeNull()
      expect(mocks.sayWatched).toHaveBeenCalledWith(SESSION_ID, true, true, 'heat')
      expect(screen.getByRole('heading', { level: 2, name: 'Heat' })).not.toBeNull()
    })

    it('says a lone match was taken as the film by itself', async () => {
      mocks.fetchMovieNight.mockResolvedValue({ ...UNSETTLED, watched: { ...UNANSWERED, choices: [choice(EXORCIST)], byRule: true } })
      renderPage()
      expect((await screen.findByText('Did you watch The Exorcist last night?')).tagName).toBe('H2')
      expect(screen.getByText('Settled by itself: everyone picked The Exorcist.')).not.toBeNull()
    })
  })

  describe('the morning after (AL5, #422)', () => {
    it('asks whether you watched it, logs it for everyone who was in, and takes your stars', async () => {
      mocks.fetchMovieNight.mockResolvedValue(OVER)
      mocks.sayWatched.mockResolvedValue({ ...OVER, watched: { ...UNANSWERED, asked: false, you: true, canUndo: true, by: BOTH, viewing: { id: 'viewing', rating: null } } })
      mocks.rateViewing.mockResolvedValue({ personalRating: 4 })
      renderPage()
      expect((await screen.findByText('Did you watch The Exorcist last night?')).tagName).toBe('H2')
      expect(screen.getByText('With Mark')).not.toBeNull()
      expect(button('Just me')).not.toBeNull()
      fireEvent.click(button('Yes, log it for us both'))

      expect(await screen.findByText('Logged for you and Mark')).not.toBeNull()
      expect(mocks.sayWatched).toHaveBeenCalledWith(SESSION_ID, true, true, null)
      expect(focused()).toBe('Logged for you and Mark')
      expect(screen.getByRole('heading', { level: 2, name: 'The Exorcist' })).not.toBeNull()
      const stars = within(screen.getByRole('group', { name: 'Your rating for The Exorcist' }))
      fireEvent.click(stars.getByRole('button', { name: '4 stars' }))
      expect(stars.getByRole('button', { name: '4 stars' }).getAttribute('aria-pressed')).toBe('true')
      await waitFor(() => expect(mocks.rateViewing).toHaveBeenCalledWith('viewing', 4))
    })

    it('puts the stars back when they were not saved', async () => {
      mocks.fetchMovieNight.mockResolvedValue({ ...OVER, watched: { ...UNANSWERED, asked: false, you: true, canUndo: true, by: BOTH, viewing: { id: 'viewing', rating: 2 } } })
      mocks.rateViewing.mockRejectedValue(new Error('No signal'))
      renderPage()
      const stars = within(await screen.findByRole('group', { name: 'Your rating for The Exorcist' }))
      fireEvent.click(stars.getByRole('button', { name: '5 stars' }))
      expect((await screen.findByRole('alert')).textContent).toBe('No signal')
      expect(stars.getAllByRole('button').map((star) => star.getAttribute('aria-pressed'))).toEqual(['true', 'true', 'false', 'false', 'false'])
    })

    it('logs it for you alone, and takes a no back', async () => {
      mocks.fetchMovieNight.mockResolvedValue(OVER)
      mocks.sayWatched
        .mockResolvedValueOnce({ ...OVER, watched: { ...UNANSWERED, asked: false, you: false, canUndo: true } })
        .mockResolvedValueOnce(OVER)
        .mockResolvedValueOnce({ ...OVER, watched: { ...UNANSWERED, asked: false, you: true, canUndo: true, by: [BOTH[0]] } })
      renderPage()
      fireEvent.click(await screen.findByRole('button', { name: 'We didn’t' }))
      expect(await screen.findByText('No problem. The Exorcist is back on the list for next time.')).not.toBeNull()
      expect(mocks.sayWatched).toHaveBeenLastCalledWith(SESSION_ID, false, true, null)

      fireEvent.click(button('Undo'))
      fireEvent.click(await screen.findByRole('button', { name: 'Just me' }))
      expect(await screen.findByText('Logged in your diary')).not.toBeNull()
      expect(mocks.sayWatched).toHaveBeenLastCalledWith(SESSION_ID, true, false, null)
    })

    it('answers only for you once somebody has answered for themselves', async () => {
      mocks.fetchMovieNight.mockResolvedValue({ ...OVER, watched: { ...UNANSWERED, justYou: true, by: [BOTH[1]] } })
      mocks.sayWatched.mockResolvedValue({ ...OVER, watched: { ...UNANSWERED, asked: false, you: false, canUndo: true, by: [BOTH[1]] } })
      renderPage()
      expect(await screen.findByText('Mark watched The Exorcist last night. Did you?')).not.toBeNull()
      expect(screen.queryByRole('button', { name: 'Just me' })).toBeNull()
      fireEvent.click(button('I didn’t'))
      await waitFor(() => expect(mocks.sayWatched).toHaveBeenCalledWith(SESSION_ID, false, false, null))
    })

    it('says who spoke first, and what they said, when an answer comes too late', async () => {
      mocks.fetchMovieNight.mockResolvedValueOnce(OVER).mockResolvedValue({ ...OVER, watched: { ...UNANSWERED, asked: false, you: true, by: BOTH, canUndo: true } })
      mocks.sayWatched.mockRejectedValue(new ApiError('Mark has already logged it for you', 409))
      renderPage()
      fireEvent.click(await screen.findByRole('button', { name: 'We didn’t' }))
      expect(await screen.findByText('Logged for you and Mark')).not.toBeNull()
      expect((await screen.findByRole('alert')).textContent).toBe('Mark has already logged it for you')
    })

    it('tells somebody who was not there who watched it, and asks them nothing', async () => {
      mocks.fetchMovieNight.mockResolvedValue({ ...OVER, people: [{ ...YOU_IN, isIn: false }, MARK_HERE, { ...SAM_ASKED, isIn: true }], watched: { ...UNANSWERED, asked: false, by: [BOTH[1], { id: SAM, displayName: 'Sam' }] } })
      renderPage()
      expect(await screen.findByText('Mark and Sam watched it.')).not.toBeNull()
      expect(screen.queryByRole('button', { name: 'Undo' })).toBeNull()
    })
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
      await films()
      expect(screen.queryByRole('button', { name: 'Move it' })).toBeNull()
    })

    it('asks before it ends for everyone, saying what becomes of it', async () => {
      mocks.fetchMovieNight.mockResolvedValue(OPEN)
      mocks.endMovieNight.mockResolvedValue({ ...OPEN, status: 'ended', endedAt: new Date().toISOString() })
      renderPage()
      fireEvent.click(await screen.findByRole('button', { name: 'End it for everyone' }))
      const sheet = within(screen.getByRole('dialog', { name: 'End it for everyone?' }))
      expect(sheet.getByText('Nobody can pick any more after that. The films and everyone’s picks are kept, under Past nights.')).not.toBeNull()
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
      mocks.sayCantMakeIt.mockResolvedValue({ ...asked, people: [{ ...YOU_IN, isIn: false, cantMakeIt: true }, MARK_HERE, SAM_ASKED] })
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
      expect(screen.queryByText(/Did you watch/)).toBeNull()
    })
  })
})

describe('MovieNightSessionPage — Add a film', () => {
  const added = (card: Partial<typeof RED_SHOES>) => {
    const item = { ...RED_SHOES, suggestionId: NEW_ID, suggestedBy: 'Craig', suggestedById: CRAIG, myVote: true, ...card }
    return { items: [item, ...LIST.items], total: 3, addedId: NEW_ID }
  }

  it('adds a film found by searching, which is then at the top and picked', async () => {
    mocks.fetchSearch.mockResolvedValue({ items: [{ ...lucky('heat', 'Heat'), bestFormatOwned: null, copyCount: 1 }], total: 1 })
    mocks.suggestMovieNightFilm.mockResolvedValue(added({ movieId: 'heat', title: 'Heat' }))
    renderPage()
    const sheet = await openAdd()
    await searchFor(sheet, 'heat')
    fireEvent.click(await sheet.findByRole('option', { name: /Heat/ }))

    await waitFor(() => expect(mocks.suggestMovieNightFilm).toHaveBeenCalledWith(SESSION_ID, { movieId: 'heat' }))
    await waitFor(() => expect(screen.queryByRole('dialog')).toBeNull())
    expect(screen.getByRole('status').textContent).toBe('Heat is at the top of everyone’s list.')
    expect((await films()).getAllByRole('listitem')[0].textContent).toContain('Your idea')
    expect(screen.getByRole('button', { name: 'Picked Heat' })).not.toBeNull()
  })

  it('adds a film with no page here by its TMDB id, with what to show for it', async () => {
    mocks.fetchSearchBeyond.mockResolvedValue({
      query: 'heat', unavailable: false,
      items: [{ tmdbId: 10001, title: 'Heat Wave', year: 1990, posterPath: '/wave.jpg', overview: '', movieId: null, lastWatchedAt: null, streamingOn: [], streamingChecked: true, maybeOwned: null }],
    })
    mocks.suggestMovieNightFilm.mockResolvedValue(added({ movieId: null, tmdbId: 10001, title: 'Heat Wave' }))
    renderPage()
    const sheet = await openAdd()
    await searchFor(sheet, 'heat')
    fireEvent.click(await sheet.findByRole('option', { name: /Heat Wave/ }))

    await waitFor(() => expect(mocks.suggestMovieNightFilm).toHaveBeenCalledWith(SESSION_ID, { tmdbId: 10001, title: 'Heat Wave', year: 1990, posterPath: '/wave.jpg' }))
  })

  it('says so when the film was already somebody’s idea, and shows the match that makes', async () => {
    mocks.suggestMovieNightFilm.mockResolvedValue({ ...LIST, items: [{ ...CARD_PLAYER, title: 'First film' }, RED_SHOES], addedId: PICKED_ID })
    renderPage()
    const sheet = await openAdd()
    fireEvent.click(await sheet.findByRole('button', { name: 'Add First film' }))
    expect((await screen.findByText(/already/)).textContent).toBe('First film was already Mark’s idea. It’s your pick now too.')

    // Adding is picking, so the night is read again and any match it made is shown.
    expect(mocks.fetchMovieNight.mock.calls.length).toBeGreaterThan(1)
  })

  it('keeps the sheet and says why when a film could not be added', async () => {
    mocks.suggestMovieNightFilm.mockRejectedValue(new Error('That movie night has ended'))
    renderPage()
    const sheet = await openAdd()
    fireEvent.click(await sheet.findByRole('button', { name: 'Add First film' }))

    expect((await sheet.findByRole('alert')).textContent).toBe('That movie night has ended')
    expect(sheet.getByRole('heading', { name: 'First film' })).not.toBeNull()
  })
})

describe('MovieNightSessionPage — Can’t think of one? (AA6)', () => {
  it('deals one as the sheet opens, never the same film twice in a run, and says when they have run out', async () => {
    mocks.dealLuckyFilm
      .mockResolvedValueOnce({ film: lucky('a', 'First film') })
      .mockResolvedValueOnce({ film: lucky('b', 'Second film') })
      .mockResolvedValueOnce({ film: null })
      .mockResolvedValueOnce({ film: lucky('a', 'First film') })
    renderPage()
    const sheet = await openAdd()
    await sheet.findByRole('heading', { name: 'First film' })
    expect(sheet.getByText('Not in your diary · Front 2nd')).not.toBeNull()
    // Within the night's own filters: the API reads them from the night.
    expect(mocks.dealLuckyFilm).toHaveBeenNthCalledWith(1, { excludedIds: [], unwatchedOnly: false, sessionId: SESSION_ID })

    fireEvent.click(sheet.getByRole('button', { name: 'Another' }))
    await sheet.findByRole('heading', { name: 'Second film' })
    expect(mocks.dealLuckyFilm).toHaveBeenNthCalledWith(2, { excludedIds: ['a'], unwatchedOnly: false, sessionId: SESSION_ID })

    fireEvent.click(sheet.getByRole('button', { name: 'Another' }))
    await sheet.findByText('That’s every film on the shelf that fits this night.')
    expect(mocks.dealLuckyFilm).toHaveBeenNthCalledWith(3, { excludedIds: ['a', 'b'], unwatchedOnly: false, sessionId: SESSION_ID })
    expect(sheet.queryByRole('button', { name: /^Add / })).toBeNull()

    fireEvent.click(sheet.getByRole('button', { name: 'Start again' }))
    await sheet.findByRole('heading', { name: 'First film' })
    expect(mocks.dealLuckyFilm).toHaveBeenLastCalledWith({ excludedIds: [], unwatchedOnly: false, sessionId: SESSION_ID })
    // Dealing is not adding.
    expect(mocks.suggestMovieNightFilm).not.toHaveBeenCalled()
  })

  it('keeps the run when the sheet is closed, and moves on from a film that was added', async () => {
    mocks.dealLuckyFilm.mockResolvedValueOnce({ film: lucky('a', 'First film') }).mockResolvedValueOnce({ film: lucky('b', 'Second film') })
    mocks.suggestMovieNightFilm.mockResolvedValue({ ...LIST, addedId: SUGGESTION_ID })
    renderPage()
    let sheet = await openAdd()
    await sheet.findByRole('heading', { name: 'First film' })
    fireEvent.click(sheet.getByRole('button', { name: 'Close' }))
    sheet = await openAdd()
    expect(sheet.getByRole('heading', { name: 'First film' })).not.toBeNull()
    expect(mocks.dealLuckyFilm).toHaveBeenCalledTimes(1)

    fireEvent.click(sheet.getByRole('button', { name: 'Add First film' }))
    await waitFor(() => expect(mocks.suggestMovieNightFilm).toHaveBeenCalledWith(SESSION_ID, { movieId: 'a' }))
    await waitFor(() => expect(screen.queryByRole('dialog')).toBeNull())
    sheet = await openAdd()
    await sheet.findByRole('heading', { name: 'Second film' })
    expect(mocks.dealLuckyFilm).toHaveBeenLastCalledWith({ excludedIds: ['a'], unwatchedOnly: false, sessionId: SESSION_ID })
  })

  it('keeps the film on the screen when the next one fails to arrive', async () => {
    mocks.dealLuckyFilm
      .mockResolvedValueOnce({ film: lucky('a', 'First film') })
      .mockRejectedValueOnce(new Error('Network down'))
      .mockResolvedValueOnce({ film: lucky('b', 'Second film') })
    renderPage()
    const sheet = await openAdd()
    await sheet.findByRole('heading', { name: 'First film' })
    fireEvent.click(sheet.getByRole('button', { name: 'Another' }))
    await sheet.findByText('Network down')
    expect(sheet.getByRole('heading', { name: 'First film' })).not.toBeNull()
    fireEvent.click(sheet.getByRole('button', { name: 'Try again' }))
    await sheet.findByRole('heading', { name: 'Second film' })
    expect(mocks.dealLuckyFilm).toHaveBeenLastCalledWith({ excludedIds: ['a'], unwatchedOnly: false, sessionId: SESSION_ID })
  })

  it('takes no second deal and no add while a film is arriving', async () => {
    let arrive!: (value: unknown) => void
    mocks.dealLuckyFilm.mockResolvedValueOnce({ film: lucky('a', 'First film') })
    renderPage()
    const sheet = await openAdd()
    await sheet.findByRole('heading', { name: 'First film' })
    mocks.dealLuckyFilm.mockImplementationOnce(() => new Promise((resolve) => { arrive = resolve }))
    fireEvent.click(sheet.getByRole('button', { name: 'Another' }))

    expect((await sheet.findByRole('button', { name: 'Looking…' }) as HTMLButtonElement).disabled).toBe(true)
    expect((sheet.getByRole('button', { name: 'Add First film' }) as HTMLButtonElement).disabled).toBe(true)
    arrive({ film: lucky('b', 'Second film') })
    await sheet.findByRole('heading', { name: 'Second film' })
  })

  it('starts afresh on another night and for another person', async () => {
    const { again } = renderPage()
    await (await openAdd()).findByRole('heading', { name: 'First film' })
    fireEvent.click(screen.getByRole('link', { name: 'Another night' }))
    await waitFor(() => expect(screen.queryByRole('dialog')).toBeNull())
    await (await openAdd()).findByRole('heading', { name: 'First film' })
    expect(mocks.dealLuckyFilm).toHaveBeenLastCalledWith({ excludedIds: [], unwatchedOnly: false, sessionId: OTHER_NIGHT })

    auth.id = MARK
    auth.displayName = 'Mark'
    again()
    await waitFor(() => expect(screen.queryByRole('dialog')).toBeNull())
    await openAdd()
    await waitFor(() => expect(mocks.dealLuckyFilm).toHaveBeenCalledTimes(3))
    expect(mocks.dealLuckyFilm).toHaveBeenLastCalledWith({ excludedIds: [], unwatchedOnly: false, sessionId: OTHER_NIGHT })
  })
})
