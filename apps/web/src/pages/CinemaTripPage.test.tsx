// @vitest-environment happy-dom
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { cleanup, fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import { MemoryRouter, Route, Routes } from 'react-router'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { detailFixture } from './cinema-films-fixture'
import { ALEX, CINEMA_NOW, CRAIG, MARK, TRIP, ticketFixture, tripFixture } from './cinema-trip-fixture'

const state = vi.hoisted(() => ({ online: true }))
const api = vi.hoisted(() => ({
  fetchCinemaTrip: vi.fn(),
  fetchCinemaFilm: vi.fn(),
  fetchInvitablePeople: vi.fn(),
  replyToCinemaTrip: vi.fn(),
  moveCinemaTrip: vi.fn(),
  keepCinemaTripTime: vi.fn(),
  inviteToCinemaTrip: vi.fn(),
  cancelCinemaTrip: vi.fn(),
  bookCinemaTripTickets: vi.fn(),
  undoCinemaTripTickets: vi.fn(),
}))
vi.mock('@/context/auth', () => ({ useAuth: () => ({ profile: { id: 'reader', role: 'viewer' } }) }))
vi.mock('@/hooks/useOnlineStatus', () => ({ useOnlineStatus: () => state.online }))
vi.mock('@/lib/api', async (importOriginal) => ({ ...(await importOriginal<typeof import('@/lib/api')>()), ...api }))
const nights = vi.hoisted(() => ({ sayTripWatched: vi.fn(), rateViewing: vi.fn(), sayWatched: vi.fn(), fetchMovieNight: vi.fn() }))
vi.mock('@/lib/movie-night-api', () => nights)

import { ApiError } from '@/lib/api'
import CinemaTripPage from './CinemaTripPage'

function setup() {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false }, mutations: { retry: false } } })
  render(
    <QueryClientProvider client={client}>
      <MemoryRouter initialEntries={[`/movie-night/trips/${TRIP}`]}>
        <Routes><Route path="/movie-night/trips/:id" element={<CinemaTripPage />} /></Routes>
      </MemoryRouter>
    </QueryClientProvider>,
  )
}

beforeEach(() => {
  state.online = true
  vi.spyOn(Date, 'now').mockReturnValue(CINEMA_NOW)
  for (const fn of [...Object.values(api), ...Object.values(nights)]) fn.mockReset()
  api.fetchCinemaFilm.mockResolvedValue(detailFixture())
  window.sessionStorage.clear()
})
afterEach(() => { cleanup(); vi.restoreAllMocks() })

describe('a cinema trip, as an invitee reads it (AC5)', () => {
  it('shows the film, the showing, Check tickets and everyone’s reply, the organiser first', async () => {
    api.fetchCinemaTrip.mockResolvedValue(tripFixture())
    setup()
    expect(await screen.findByRole('heading', { level: 1, name: 'A returning favourite' })).toBeTruthy()
    expect(screen.getByText('Tue 3 Nov · 21:00 · ODEON Kilmarnock')).toBeTruthy()
    const tickets = screen.getByRole('link', { name: /Check tickets at ODEON Kilmarnock/ })
    expect(tickets.getAttribute('href')).toContain('odeon.co.uk/ticketing')
    expect(screen.getByRole('link', { name: 'Every showing of this film' }).getAttribute('href')).toBe('/movie-night/cinema/tmdb-1417')
    const going = within(screen.getByRole('region', { name: 'Who’s going' }))
    expect(going.getByText('1 going · 2 no reply yet')).toBeTruthy()
    const rows = going.getAllByRole('listitem').map((row) => row.textContent)
    expect(rows).toEqual(['CraigOrganising', 'AlexNo reply yet', 'Mark (you)No reply yet'])
    // An invitee has no organiser's controls.
    expect(screen.queryByRole('region', { name: 'Change the trip' })).toBeNull()
  })

  it('opens each person’s page from their name, and You from the reader’s own — AE9', async () => {
    api.fetchCinemaTrip.mockResolvedValue(tripFixture())
    setup()
    const going = within(await screen.findByRole('region', { name: 'Who’s going' }))
    // Mark is reading: the organiser's and Alex's names open their pages; his own opens You.
    expect(going.getByRole('link', { name: 'Craig' }).getAttribute('href')).toBe(`/people/${CRAIG}`)
    expect(going.getByRole('link', { name: 'Alex' }).getAttribute('href')).toBe(`/people/${ALEX}`)
    expect(going.getByRole('link', { name: 'Mark (you)' }).getAttribute('href')).toBe('/you')
  })

  it('replies against the trip’s revision, and the answer redraws the page', async () => {
    api.fetchCinemaTrip.mockResolvedValue(tripFixture({ revision: 3 }))
    api.replyToCinemaTrip.mockResolvedValue(tripFixture({ revision: 3, yourReply: 'going', counts: { going: 2, notGoing: 0, anotherTime: 0, invited: 1 } }))
    setup()
    const reply = within(await screen.findByRole('region', { name: 'Your reply' }))
    fireEvent.click(reply.getByRole('button', { name: 'I’m going' }))
    await waitFor(() => expect(api.replyToCinemaTrip).toHaveBeenCalledWith(TRIP, { revision: 3, reply: 'going' }))
    expect(await screen.findByText('2 going · 1 no reply yet')).toBeTruthy()
  })

  it('asks first, with the tickets a plain link after who is going, until the reader is going (AL1)', async () => {
    const asked = tripFixture()
    const going = (reply: 'going' | 'notGoing') => tripFixture({
      yourReply: reply, invitees: asked.invitees.map((person) => (person.isYou ? { ...person, reply, replyRevision: 1 } : person)),
    })
    api.fetchCinemaTrip.mockResolvedValue(asked)
    api.replyToCinemaTrip.mockResolvedValueOnce(going('going')).mockResolvedValueOnce(going('notGoing'))
    setup()
    const question = await screen.findByRole('heading', { name: 'Can you make it?' })
    const before = (a: Element, b: Element) => Boolean(a.compareDocumentPosition(b) & Node.DOCUMENT_POSITION_FOLLOWING)
    const whos = screen.getByRole('region', { name: 'Who’s going' })
    const link = screen.getByRole('link', { name: /Check tickets/ })
    expect(before(question, whos)).toBe(true)
    expect(before(whos, link)).toBe(true)
    expect(link.className).not.toContain('bg-primary')

    fireEvent.click(screen.getByRole('button', { name: 'I’m going' }))
    const said = await screen.findByRole('heading', { name: 'You’re going' })
    expect(document.activeElement).toBe(said)
    const main = screen.getByRole('link', { name: /Check tickets/ })
    expect(before(main, screen.getByRole('region', { name: 'Who’s going' }))).toBe(true)
    expect(main.className).toContain('bg-primary')
    expect(screen.queryByRole('button', { name: 'I’m going' })).toBeNull()

    fireEvent.click(screen.getByRole('button', { name: 'Change my answer' }))
    expect(screen.getByRole('button', { name: 'I’m going' }).getAttribute('aria-pressed')).toBe('true')
    fireEvent.click(screen.getByRole('button', { name: 'Can’t make it' }))
    expect(await screen.findByRole('heading', { name: 'You can’t make it' })).toBeTruthy()
    expect(screen.queryByRole('link', { name: /Check tickets/ })).toBeNull()
  })

  it('says the time the reader suggested, and that the organiser decides (AL1)', async () => {
    const asked = tripFixture()
    const suggestion = { showingId: detailFixture().showings[2]?.id ?? null, venueName: 'ODEON Kilmarnock', startsAtUtc: '2026-11-04T18:30:00Z', formats: [], flag: null }
    api.fetchCinemaTrip.mockResolvedValue(tripFixture({
      yourReply: 'anotherTime', invitees: asked.invitees.map((person) => (person.isYou ? { ...person, reply: 'anotherTime' as const, replyRevision: 1, suggestion } : person)),
    }))
    setup()
    expect(await screen.findByRole('heading', { name: 'You suggested Wed 4 Nov 18:30' })).toBeTruthy()
    expect(screen.getByText('ODEON Kilmarnock. Craig can accept it or keep the time.')).toBeTruthy()
    fireEvent.click(screen.getByRole('button', { name: 'Change my answer' }))
    fireEvent.click(screen.getByRole('button', { name: 'Keep my answer' }))
    expect(screen.getByRole('heading', { name: 'You suggested Wed 4 Nov 18:30' })).toBeTruthy()
  })

  it('suggests another of the film’s confirmed times, never the trip’s own', async () => {
    api.fetchCinemaTrip.mockResolvedValue(tripFixture())
    api.replyToCinemaTrip.mockResolvedValue(tripFixture())
    setup()
    fireEvent.click(await screen.findByRole('button', { name: 'Another time' }))
    const own = detailFixture().showings[1]
    // AL1 (#422): the same sheet as proposing, open on the trip's own day.
    expect(await screen.findByRole('dialog', { name: 'What would suit you?' })).toBeTruthy()
    expect(screen.getByText('Craig asked for Tue 3 Nov 21:00.')).toBeTruthy()
    const pick = await screen.findByRole('button', { name: /^20:00 IMAX at Vue Glasgow St Enoch/ })
    expect(screen.getByRole('button', { name: 'Tue 3 Nov' }).getAttribute('aria-pressed')).toBe('true')
    expect(screen.queryByRole('button', { name: /^21:00 at ODEON Kilmarnock/ })).toBeNull()
    expect(screen.getByRole('button', { name: 'Suggest this time' }).hasAttribute('disabled')).toBe(true)
    fireEvent.click(pick)
    fireEvent.click(screen.getByRole('button', { name: 'Suggest this time' }))
    await waitFor(() => expect(api.replyToCinemaTrip).toHaveBeenCalledWith(TRIP, {
      revision: 1, reply: 'anotherTime', showingId: detailFixture().showings[0]?.id,
    }))
    expect(own).toBeTruthy()
    await waitFor(() => expect(screen.queryByRole('dialog')).toBeNull())
  })

  it('keeps a refused suggestion’s sheet open, and says why in it (AL1)', async () => {
    api.fetchCinemaTrip.mockResolvedValue(tripFixture())
    api.replyToCinemaTrip.mockRejectedValue(new ApiError('The trip has moved. Check the new time and reply again.', 409))
    setup()
    fireEvent.click(await screen.findByRole('button', { name: 'Another time' }))
    const sheet = within(await screen.findByRole('dialog', { name: 'What would suit you?' }))
    fireEvent.click(await sheet.findByRole('button', { name: /^20:00 IMAX at Vue Glasgow St Enoch/ }))
    fireEvent.click(sheet.getByRole('button', { name: 'Suggest this time' }))
    expect((await sheet.findByRole('alert')).textContent).toBe('The trip has moved. Check the new time and reply again.')
    expect(screen.getAllByRole('alert')).toHaveLength(1)
  })

  it('says a refusal in the API’s words, and reads the trip again', async () => {
    api.fetchCinemaTrip.mockResolvedValue(tripFixture())
    api.replyToCinemaTrip.mockRejectedValue(new ApiError('The trip has moved. Check the new time and reply again.', 409))
    setup()
    fireEvent.click(await screen.findByRole('button', { name: 'Can’t make it' }))
    expect((await screen.findByRole('alert')).textContent).toBe('The trip has moved. Check the new time and reply again.')
    await waitFor(() => expect(api.fetchCinemaTrip).toHaveBeenCalledTimes(2))
  })

  it('writes nothing offline, and says when it can', async () => {
    state.online = false
    api.fetchCinemaTrip.mockResolvedValue(tripFixture())
    setup()
    const reply = within(await screen.findByRole('region', { name: 'Your reply' }))
    expect(reply.getByRole('button', { name: 'I’m going' }).hasAttribute('disabled')).toBe(true)
    expect(screen.getByText('You’re offline. Reply when you have signal.')).toBeTruthy()
    // Ticket links pause offline, as on the film page.
    expect(screen.queryByRole('link', { name: /Check tickets/ })).toBeNull()
  })

  it('says a withdrawn time without asking an invitee to act, and drops Check tickets', async () => {
    const trip = tripFixture()
    api.fetchCinemaTrip.mockResolvedValue({ ...trip, showing: { ...trip.showing, flag: 'withdrawn', live: null, venue: null } })
    setup()
    expect(await screen.findByText('ODEON Kilmarnock no longer lists this time.')).toBeTruthy()
    expect(screen.queryByText(/Pick another time or cancel/)).toBeNull()
    expect(screen.queryByRole('link', { name: /Check tickets/ })).toBeNull()
  })

  it('reads a cancelled trip as frozen, with no reply buttons', async () => {
    api.fetchCinemaTrip.mockResolvedValue(tripFixture({ status: 'cancelled', cancelledAtUtc: '2026-11-03T15:00:00Z' }))
    setup()
    expect(await screen.findByText('Craig cancelled this trip.')).toBeTruthy()
    expect(screen.queryByRole('region', { name: 'Your reply' })).toBeNull()
  })

  it('answers someone not on the trip as no trip at all', async () => {
    api.fetchCinemaTrip.mockRejectedValue(new ApiError('Trip not found', 404))
    setup()
    expect(await screen.findByText('Trip not found')).toBeTruthy()
  })
})

describe('who has been told of a cinema trip (AL3, #422)', () => {
  const told = { state: 'told' as const, at: '2026-11-03T15:20:00Z', why: null }
  const missed = { state: 'notTold' as const, at: null, why: 'noPhone' as const }
  const asked = (asCraig: boolean) => {
    const trip = tripFixture({ asCraig })
    return tripFixture({ asCraig, invitees: trip.invitees.map((person) => (person.profileId === ALEX ? { ...person, told: missed } : asCraig ? { ...person, told } : person)) })
  }

  it('tells the organiser who has been told, and why not, with the link to send', async () => {
    const share = vi.fn().mockResolvedValue(undefined)
    vi.stubGlobal('navigator', { ...navigator, share })
    api.fetchCinemaTrip.mockResolvedValue(asked(true))
    setup()
    const going = within(await screen.findByRole('region', { name: 'Who’s going' }))
    expect(going.getByText(/^1 going · 1 no reply yet/).textContent).toBe('1 going · 1 no reply yet · Alex not told yet')
    expect(going.getAllByRole('listitem').map((row) => row.textContent)).toEqual(['Craig (you)Organising', 'AlexNot told yet', 'MarkTold 15:20, no reply yet'])
    expect(going.getByText('Alex has no phone set up for notifications, so send the link yourself.')).toBeTruthy()

    fireEvent.click(going.getByRole('button', { name: 'Share the link' }))
    await waitFor(() => expect(share).toHaveBeenCalledWith({
      title: 'Cinema trip', text: 'A returning favourite, Tue 3 Nov 21:00. Can you make it?', url: `${window.location.origin}/movie-night/trips/${TRIP}`,
    }))
    vi.unstubAllGlobals()
  })

  it('tells everyone else who has not been told, and leaves the link to the organiser', async () => {
    api.fetchCinemaTrip.mockResolvedValue(asked(false))
    setup()
    const going = within(await screen.findByRole('region', { name: 'Who’s going' }))
    expect(going.getAllByRole('listitem').map((row) => row.textContent)).toEqual(['CraigOrganising', 'AlexNot told yet', 'Mark (you)No reply yet'])
    expect(going.queryByRole('button', { name: 'Share the link' })).toBeNull()
  })
})

describe('a cinema trip, as its organiser reads it (AC5)', () => {
  const suggesting = () => {
    const trip = tripFixture({ asCraig: true })
    return tripFixture({
      asCraig: true,
      counts: { going: 1, notGoing: 0, anotherTime: 1, invited: 1 },
      invitees: trip.invitees.map((person) => person.profileId === MARK ? {
        ...person, reply: 'anotherTime' as const, replyRevision: 2, repliedAtUtc: '2026-11-03T13:00:00Z',
        suggestion: { showingId: detailFixture().showings[2]?.id ?? null, venueName: 'ODEON Kilmarnock', startsAtUtc: '2026-11-04T18:30:00Z', formats: [], flag: null },
      } : person),
    })
  }

  it('accepts a suggestion, naming whose and the reply it was shown at', async () => {
    api.fetchCinemaTrip.mockResolvedValue(suggesting())
    api.moveCinemaTrip.mockResolvedValue(tripFixture({ asCraig: true, revision: 2 }))
    setup()
    expect(await screen.findByText('Suggests Wed 4 Nov 18:30 · ODEON Kilmarnock')).toBeTruthy()
    fireEvent.click(screen.getByRole('button', { name: 'Accept this time' }))
    await waitFor(() => expect(api.moveCinemaTrip).toHaveBeenCalledWith(TRIP, {
      revision: 1, showingId: detailFixture().showings[2]?.id, fromProfileId: MARK, fromReplyRevision: 2,
    }))
  })

  it('keeps the trip’s time, telling the suggester', async () => {
    api.fetchCinemaTrip.mockResolvedValue(suggesting())
    api.keepCinemaTripTime.mockResolvedValue(tripFixture({ asCraig: true }))
    setup()
    fireEvent.click(await screen.findByRole('button', { name: 'Keep this time' }))
    await waitFor(() => expect(api.keepCinemaTripTime).toHaveBeenCalledWith(TRIP, { profileId: MARK, replyRevision: 2 }))
  })

  it('cannot accept a suggestion the cinema no longer lists', async () => {
    const trip = suggesting()
    trip.invitees = trip.invitees.map((person) => person.suggestion ? { ...person, suggestion: { ...person.suggestion, flag: 'withdrawn' as const } } : person)
    api.fetchCinemaTrip.mockResolvedValue(trip)
    setup()
    expect(await screen.findByText(/no longer listed/)).toBeTruthy()
    expect(screen.getByRole('button', { name: 'Accept this time' }).hasAttribute('disabled')).toBe(true)
  })

  it('is asked to pick another time or cancel when the cinema withdraws the time', async () => {
    const trip = tripFixture({ asCraig: true })
    api.fetchCinemaTrip.mockResolvedValue({ ...trip, showing: { ...trip.showing, flag: 'cancelled', live: null, venue: null } })
    setup()
    expect(await screen.findByText('ODEON Kilmarnock has cancelled this showing. Pick another time or cancel.')).toBeTruthy()
  })

  it('moves the trip to a time of their own', async () => {
    api.fetchCinemaTrip.mockResolvedValue(tripFixture({ asCraig: true }))
    api.moveCinemaTrip.mockResolvedValue(tripFixture({ asCraig: true, revision: 2 }))
    setup()
    fireEvent.click(await screen.findByRole('button', { name: 'Move to another time' }))
    expect(await screen.findByText('Now Tue 3 Nov 21:00. Everyone is asked again.')).toBeTruthy()
    fireEvent.click(await screen.findByRole('button', { name: 'Wed 4 Nov' }))
    fireEvent.click(await screen.findByRole('button', { name: /^18:30 at ODEON Kilmarnock/ }))
    fireEvent.click(screen.getByRole('button', { name: 'Move the trip' }))
    await waitFor(() => expect(api.moveCinemaTrip).toHaveBeenCalledWith(TRIP, { revision: 1, showingId: detailFixture().showings[2]?.id }))
  })

  it('invites more people, offering only those not on the trip', async () => {
    api.fetchCinemaTrip.mockResolvedValue(tripFixture({ asCraig: true }))
    api.fetchInvitablePeople.mockResolvedValue({ people: [
      { profileId: ALEX, displayName: 'Alex', isYou: false, lastWatchedOn: null },
      { profileId: MARK, displayName: 'Mark', isYou: false, lastWatchedOn: null },
      { profileId: '00000000-0000-4000-8000-000000000799', displayName: 'Sam', isYou: false, lastWatchedOn: '2025-02-01' },
    ], seenKnown: true })
    api.inviteToCinemaTrip.mockResolvedValue(tripFixture({ asCraig: true }))
    setup()
    fireEvent.click(await screen.findByRole('button', { name: 'Invite more' }))
    const sam = await screen.findByRole('checkbox', { name: 'Sam' })
    // AE6: asked for the trip's film, so each person says whether they have seen it.
    expect(api.fetchInvitablePeople).toHaveBeenCalledWith(tripFixture({ asCraig: true }).filmKey)
    expect(document.getElementById(sam.getAttribute('aria-describedby') ?? '')?.textContent).toBe('Seen · 1 Feb 2025')
    expect(screen.queryByRole('checkbox', { name: 'Mark' })).toBeNull()
    expect((sam as HTMLInputElement).checked).toBe(false)
    fireEvent.click(sam)
    fireEvent.click(screen.getByRole('button', { name: 'Send invitations' }))
    await waitFor(() => expect(api.inviteToCinemaTrip).toHaveBeenCalledWith(TRIP, ['00000000-0000-4000-8000-000000000799']))
  })

  it('cancels only after saying so', async () => {
    api.fetchCinemaTrip.mockResolvedValue(tripFixture({ asCraig: true }))
    api.cancelCinemaTrip.mockResolvedValue(tripFixture({ asCraig: true, status: 'cancelled', cancelledAtUtc: '2026-11-03T17:00:00Z' }))
    setup()
    fireEvent.click(await screen.findByRole('button', { name: 'Cancel trip' }))
    expect(api.cancelCinemaTrip).not.toHaveBeenCalled()
    fireEvent.click(screen.getByRole('button', { name: 'Cancel the trip' }))
    await waitFor(() => expect(api.cancelCinemaTrip).toHaveBeenCalledWith(TRIP))
    expect(await screen.findByText('You cancelled this trip.')).toBeTruthy()
  })
})

describe('tickets booked on a cinema trip (AN1, #430)', () => {
  const craig = { profileId: CRAIG, displayName: 'Craig' }
  const mark = { profileId: MARK, displayName: 'Mark', isYou: true }
  const alex = { profileId: ALEX, displayName: 'Alex' }
  /** Mark reading, Mark going; Alex still to reply unless `alexGoing`. */
  const going = (tickets: ReturnType<typeof ticketFixture>[] = [], { alexGoing = false, revision = 1 } = {}) => {
    const base = tripFixture()
    return tripFixture({
      revision,
      yourReply: 'going',
      tickets,
      invitees: base.invitees.map((person) => (person.isYou || alexGoing ? { ...person, reply: 'going' as const, replyRevision: 1 } : person)),
      counts: { going: alexGoing ? 3 : 2, notGoing: 0, anotherTime: 0, invited: alexGoing ? 0 : 1 },
    })
  }

  it('leads with Did you book? back from Check tickets, and books against the revision', async () => {
    api.fetchCinemaTrip.mockResolvedValue(going([], { revision: 4 }))
    const answer = '00000000-0000-4000-8000-000000000997'
    api.bookCinemaTripTickets.mockResolvedValue(going([ticketFixture(craig, { by: mark, everyone: true, answer }), ticketFixture(mark, { by: mark, everyone: true, answer })], { revision: 4 }))
    setup()
    await screen.findByRole('heading', { name: 'You’re going' })
    expect(screen.queryByRole('region', { name: 'Did you book?' })).toBeNull()
    fireEvent.click(screen.getByRole('link', { name: /Check tickets/ }))
    const asked = await screen.findByRole('region', { name: 'Did you book?' })
    // It leads: before the reader's own answer.
    expect(asked.compareDocumentPosition(screen.getByRole('region', { name: 'Your reply' })) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy()
    expect(within(asked).getAllByRole('button').map((button) => button.textContent)).toEqual(['For everyone going', 'Just mine', 'Not yet'])
    fireEvent.click(within(asked).getByRole('button', { name: 'For everyone going' }))
    await waitFor(() => expect(api.bookCinemaTripTickets).toHaveBeenCalledWith(TRIP, { revision: 4, forEveryone: true }))
    expect(await screen.findByText('Tickets: you booked for everyone')).toBeTruthy()
    expect(screen.queryByRole('region', { name: 'Did you book?' })).toBeNull()
  })

  it('puts the question away on Not yet, and still asks after the page reloads', async () => {
    api.fetchCinemaTrip.mockResolvedValue(going())
    setup()
    await screen.findByRole('heading', { name: 'You’re going' })
    fireEvent.click(screen.getByRole('link', { name: /Check tickets/ }))
    expect(await screen.findByRole('region', { name: 'Did you book?' })).toBeTruthy()
    cleanup()
    setup()
    const asked = await screen.findByRole('region', { name: 'Did you book?' })
    fireEvent.click(within(asked).getByRole('button', { name: 'Not yet' }))
    expect(screen.queryByRole('region', { name: 'Did you book?' })).toBeNull()
    expect(api.bookCinemaTripTickets).not.toHaveBeenCalled()
  })

  it('offers the Tickets line under Who’s going until everyone going has one', async () => {
    api.fetchCinemaTrip.mockResolvedValue(going([ticketFixture(alex)], { alexGoing: true }))
    api.bookCinemaTripTickets.mockResolvedValue(going([ticketFixture(alex), ticketFixture(mark)], { alexGoing: true }))
    setup()
    const line = within(await screen.findByRole('group', { name: 'Tickets' }))
    expect(line.getByText('Tickets: Craig: not yet · Alex has a ticket · You: not yet')).toBeTruthy()
    fireEvent.click(line.getByRole('button', { name: 'I booked just mine' }))
    await waitFor(() => expect(api.bookCinemaTripTickets).toHaveBeenCalledWith(TRIP, { revision: 1, forEveryone: false }))
    expect(await screen.findByText('Tickets: Craig: not yet · Alex has a ticket · You have a ticket')).toBeTruthy()
    expect(screen.queryByRole('button', { name: 'I booked just mine' })).toBeNull()
    expect(screen.getByRole('button', { name: 'I booked for everyone going' })).toBeTruthy()
  })

  it('makes Check tickets a plain link once everyone going has a ticket, and asks nothing', async () => {
    api.fetchCinemaTrip.mockResolvedValue(going([ticketFixture(craig, { by: craig, everyone: true, answer: TRIP }), ticketFixture(mark, { by: craig, everyone: true, answer: TRIP })]))
    setup()
    expect(await screen.findByText('Tickets: Craig booked for everyone')).toBeTruthy()
    const link = screen.getByRole('link', { name: /Check tickets/ })
    expect(link.className).not.toContain('bg-primary')
    fireEvent.click(link)
    expect(screen.queryByRole('region', { name: 'Did you book?' })).toBeNull()
    expect(screen.queryByRole('button', { name: /I booked/ })).toBeNull()
    // Not Mark's answer: no Undo for him.
    expect(screen.queryByRole('button', { name: /^Undo/ })).toBeNull()
  })

  it('lets whoever said it take it back, exactly that answer', async () => {
    const answer = '00000000-0000-4000-8000-000000000999'
    api.fetchCinemaTrip.mockResolvedValue(going([ticketFixture(mark, { answer })]))
    api.undoCinemaTripTickets.mockResolvedValue(going())
    setup()
    fireEvent.click(await screen.findByRole('button', { name: 'Undo: your ticket' }))
    await waitFor(() => expect(api.undoCinemaTripTickets).toHaveBeenCalledWith(TRIP, { revision: 1, answerId: answer }))
    expect(await screen.findByText('Tickets: not booked yet')).toBeTruthy()
  })

  it('shows a ticket for the old time as for that time, with its Undo', async () => {
    const answer = '00000000-0000-4000-8000-000000000998'
    api.fetchCinemaTrip.mockResolvedValue(going([ticketFixture(mark, { answer, current: false, startsAtUtc: '2026-11-03T19:00:00Z' })], { revision: 2 }))
    setup()
    expect(await screen.findByText(/^You have a ticket for the old time, Tue 3 Nov 19:00 at ODEON Kilmarnock/)).toBeTruthy()
    expect(screen.getByText('Tickets: not booked yet')).toBeTruthy()
    fireEvent.click(screen.getByRole('button', { name: 'Undo: your ticket for the old time' }))
    await waitFor(() => expect(api.undoCinemaTripTickets).toHaveBeenCalledWith(TRIP, { revision: 2, answerId: answer }))
  })

  it('warns the organiser before moving or cancelling a trip with tickets', async () => {
    const booked = tripFixture({ asCraig: true, tickets: [ticketFixture({ ...craig, isYou: true })] })
    api.fetchCinemaTrip.mockResolvedValue(booked)
    setup()
    fireEvent.click(await screen.findByRole('button', { name: 'Move to another time' }))
    expect(await screen.findByText('You have booked tickets for 21:00. Moving the trip does not change them. Now Tue 3 Nov 21:00. Everyone is asked again.')).toBeTruthy()
    fireEvent.keyDown(document.activeElement ?? document.body, { key: 'Escape' })
    fireEvent.click(await screen.findByRole('button', { name: 'Cancel trip' }))
    expect(screen.getByText('You have booked tickets. Cancelling the trip does not cancel them.')).toBeTruthy()
  })

  it('asks nothing once the showing has started', async () => {
    vi.spyOn(Date, 'now').mockReturnValue(Date.parse('2026-11-03T21:30:00Z'))
    api.fetchCinemaTrip.mockResolvedValue(going())
    setup()
    expect(await screen.findByText('This showing has started.')).toBeTruthy()
    expect(screen.getByText('Tickets: not booked yet')).toBeTruthy()
    expect(screen.queryByRole('button', { name: /I booked/ })).toBeNull()
  })
})

describe('"Did you watch it?" on a trip after its showing (AN2, #430)', () => {
  const CRAIG_SAID = { id: CRAIG, displayName: 'Craig' }
  const YOU = { id: 'reader', displayName: 'Mark' }
  /** Mark reading, Mark and Craig going, the showing gone; Alex can't make it. */
  const after = (watched: object | null) => {
    const base = tripFixture()
    return tripFixture({
      status: 'past',
      yourReply: 'going',
      invitees: base.invitees.map((person) => ({ ...person, reply: person.isYou ? 'going' as const : 'notGoing' as const, replyRevision: 1 })),
      counts: { going: 2, notGoing: 1, anotherTime: 0, invited: 0 },
      watched: watched && { day: '2026-11-03', asked: true, justYou: false, you: null, canUndo: false, by: [], viewing: null, choices: [], byRule: false, ...watched },
    })
  }

  it('asks in Home’s words, with everyone going and nobody else, and answers for both', async () => {
    const answered = after({ asked: false, you: true, canUndo: true, by: [CRAIG_SAID, YOU], viewing: { id: 'v', rating: null } })
    // Read again after the answer, as the API then has it.
    api.fetchCinemaTrip.mockResolvedValueOnce(after({})).mockResolvedValue(answered)
    nights.sayTripWatched.mockResolvedValue(answered)
    setup()
    const asked = await screen.findByRole('region', { name: /^Did you watch A returning favourite/ })
    expect(within(asked).getByText('With Craig')).toBeTruthy()
    fireEvent.click(within(asked).getByRole('button', { name: 'Yes, log it for us both' }))
    await waitFor(() => expect(nights.sayTripWatched).toHaveBeenCalledWith(TRIP, true, true))
    const said = await screen.findByRole('region', { name: 'After the showing' })
    expect(within(said).getByText('You and Craig saw it')).toBeTruthy()
    expect(within(said).getByRole('button', { name: 'Undo' })).toBeTruthy()
    expect(within(said).getByText('What did you think of A returning favourite?')).toBeTruthy()
  })

  it('says what somebody else said for you, with Undo for you alone', async () => {
    api.fetchCinemaTrip.mockResolvedValueOnce(after({ asked: false, you: true, canUndo: true, by: [CRAIG_SAID, YOU] })).mockResolvedValue(after({}))
    nights.sayTripWatched.mockResolvedValue(after({}))
    setup()
    const said = await screen.findByRole('region', { name: 'After the showing' })
    expect(within(said).getByText('You and Craig saw it')).toBeTruthy()
    fireEvent.click(within(said).getByRole('button', { name: 'Undo' }))
    await waitFor(() => expect(nights.sayTripWatched).toHaveBeenCalledWith(TRIP, null, true))
    expect(await screen.findByRole('region', { name: /^Did you watch/ })).toBeTruthy()
  })

  it('shows the refusal’s words, then what was said since', async () => {
    api.fetchCinemaTrip.mockResolvedValueOnce(after({}))
    api.fetchCinemaTrip.mockResolvedValue(after({ asked: false, you: false, canUndo: true, by: [] }))
    nights.sayTripWatched.mockRejectedValue(new ApiError('Craig has already said you didn’t watch it', 409))
    setup()
    fireEvent.click(await screen.findByRole('button', { name: 'Yes, log it for us both' }))
    expect((await screen.findByRole('alert')).textContent).toBe('Craig has already said you didn’t watch it')
    expect(await screen.findByText('You didn’t watch it.')).toBeTruthy()
  })

  it('asks nothing before the morning after, of a cancelled trip, or of a listing with no film', async () => {
    api.fetchCinemaTrip.mockResolvedValue(after(null))
    setup()
    await screen.findByRole('heading', { level: 1 })
    expect(screen.queryByRole('region', { name: /Did you watch|After the showing/ })).toBeNull()
  })

  it('says nothing to somebody not going while nobody going has said', async () => {
    api.fetchCinemaTrip.mockResolvedValue(after({ asked: false }))
    setup()
    await screen.findByRole('heading', { level: 1 })
    expect(screen.queryByRole('region', { name: /Did you watch|After the showing/ })).toBeNull()
  })
})
