// @vitest-environment happy-dom
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { cleanup, fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import { MemoryRouter } from 'react-router'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import type { ErasePlan, PeopleResponse, PersonRow, SetupLinkIssued } from '@mcu/shared/people'

const api = vi.hoisted(() => ({
  fetchPeople: vi.fn(),
  addPerson: vi.fn(),
  changePerson: vi.fn(),
  pausePerson: vi.fn(),
  resumePerson: vi.fn(),
  resetPerson: vi.fn(),
  setAssistantLimits: vi.fn(),
  fetchErasePlan: vi.fn(),
  erasePerson: vi.fn(),
}))
vi.mock('@/lib/people-api', async (importOriginal) => ({
  ...(await importOriginal<typeof import('@/lib/people-api')>()),
  ...api,
}))

import PeopleAdminPage from './PeopleAdminPage'

const TOKEN = 'k'.repeat(43)

function person(overrides: Partial<PersonRow>): PersonRow {
  return {
    id: crypto.randomUUID(),
    displayName: 'Someone',
    access: 'full',
    state: 'active',
    keepsShelves: false,
    lastSignInUtc: '2026-12-14T09:12:00Z',
    isYou: false,
    setupLinkExpiresUtc: null,
    assistantLimits: null,
    letterboxdReadNothingUtc: null,
    ...overrides,
  }
}

const CRAIG = person({ displayName: 'Craig', access: 'admin', isYou: true })
const MARK = person({ displayName: 'Mark', keepsShelves: true })
const SAM = person({
  displayName: 'Sam',
  access: 'member',
  state: 'waiting',
  lastSignInUtc: null,
  setupLinkExpiresUtc: '2026-12-17T05:10:00Z',
  assistantLimits: { dailyMessageCap: 50, dailyCostCapUsd: '2.00' },
})
const PAT = person({
  displayName: 'Pat',
  access: 'member',
  state: 'paused',
  assistantLimits: { dailyMessageCap: 50, dailyCostCapUsd: '2.00' },
})
const PEOPLE: PeopleResponse = {
  items: [CRAIG, MARK, SAM, PAT],
  houseMaximum: { dailyMessageCap: 200, dailyCostCapUsd: '10.00' },
}

function issuedFor(row: PersonRow): SetupLinkIssued {
  return { person: row, setupToken: TOKEN, expiresUtc: '2026-12-17T05:10:00Z' }
}

function renderPage() {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } })
  render(
    <QueryClientProvider client={client}>
      <MemoryRouter>
        <PeopleAdminPage />
      </MemoryRouter>
    </QueryClientProvider>,
  )
}

async function card(name: string) {
  return within(await screen.findByRole('article', { name }))
}

const writeText = vi.fn()

beforeEach(() => {
  for (const mock of Object.values(api)) mock.mockReset()
  api.fetchPeople.mockResolvedValue(PEOPLE)
  writeText.mockReset().mockResolvedValue(undefined)
  Object.defineProperty(navigator, 'clipboard', { value: { writeText }, configurable: true })
})

afterEach(() => {
  cleanup()
  vi.restoreAllMocks()
})

describe('the People screen — AJ3', () => {
  it('lists everyone with access, state and last sign-in, and offers nothing on an admin', async () => {
    renderPage()
    const craig = await card('Craig')
    expect(craig.getByText('You')).not.toBeNull()
    expect(craig.getByText('Admin')).not.toBeNull()
    expect(craig.queryByRole('button')).toBeNull()

    const mark = await card('Mark')
    expect(mark.getByText('Active')).not.toBeNull()
    expect((mark.getByRole('checkbox', { name: /Keeps the shelves/ }) as HTMLInputElement).checked).toBe(true)
    expect(mark.getByText(/^Last signed in 14 Dec/)).not.toBeNull()

    const sam = await card('Sam')
    expect(sam.getByText('Waiting for setup')).not.toBeNull()
    expect(sam.getByText('Never signed in')).not.toBeNull()
    expect(sam.getByText(/Their setup link works until 17 Dec/)).not.toBeNull()
    expect(sam.getByRole('button', { name: 'New setup link' })).not.toBeNull()
    // A member keeps no shelves, so there is no switch to offer.
    expect(sam.queryByRole('checkbox')).toBeNull()

    const pat = await card('Pat')
    expect(pat.getByText('Paused')).not.toBeNull()
    expect((pat.getByRole('button', { name: 'Reset PIN' }) as HTMLButtonElement).disabled).toBe(true)
    expect(pat.getByRole('button', { name: 'Resume' })).not.toBeNull()
  })

  it('names a person whose Letterboxd diary read nothing, and nobody else (AS5)', async () => {
    const robin = person({ displayName: 'Robin', access: 'member', letterboxdReadNothingUtc: '2026-12-19T16:02:00Z', assistantLimits: { dailyMessageCap: 50, dailyCostCapUsd: '2.00' } })
    api.fetchPeople.mockResolvedValue({ ...PEOPLE, items: [...PEOPLE.items, robin] })
    renderPage()

    const row = await card('Robin')
    expect(row.getByText(/^Letterboxd returned no diary entries for their username on 19 Dec/)).not.toBeNull()
    expect(row.getByText(/Ask them to check it is right and their diary is public\.$/)).not.toBeNull()
    expect((await card('Mark')).queryByText(/Letterboxd returned/)).toBeNull()
  })

  it('adds a person and shows their link once, with Copy', async () => {
    const alex = person({ displayName: 'Alex', access: 'member', state: 'waiting' })
    api.addPerson.mockResolvedValue(issuedFor(alex))
    renderPage()
    await card('Craig')

    fireEvent.change(screen.getByLabelText('Name'), { target: { value: 'Alex' } })
    fireEvent.click(screen.getByRole('button', { name: 'Add and make a setup link' }))

    const dialog = within(await screen.findByRole('dialog'))
    const link = `${window.location.origin}/setup#${TOKEN}`
    expect(api.addPerson).toHaveBeenCalledWith({ displayName: 'Alex', access: 'member' })
    expect((dialog.getByLabelText('Setup link') as HTMLInputElement).value).toBe(link)
    fireEvent.click(dialog.getByRole('button', { name: 'Copy' }))
    await waitFor(() => expect(writeText).toHaveBeenCalledWith(link))
    expect(await dialog.findByRole('button', { name: 'Copied' })).not.toBeNull()

    fireEvent.click(dialog.getByRole('button', { name: 'Done' }))
    expect(screen.queryByRole('dialog')).toBeNull()
    expect(document.body.innerHTML).not.toContain(TOKEN)
  })

  it('adds someone with full access when asked to', async () => {
    api.addPerson.mockResolvedValue(issuedFor(person({ displayName: 'Lee' })))
    renderPage()
    await card('Craig')
    const form = within(screen.getByRole('form', { name: 'Add a person' }))
    fireEvent.change(form.getByLabelText('Name'), { target: { value: 'Lee' } })
    fireEvent.click(form.getByRole('button', { name: 'Full access' }))
    fireEvent.click(form.getByRole('button', { name: 'Add and make a setup link' }))
    await waitFor(() => expect(api.addPerson).toHaveBeenCalledWith({ displayName: 'Lee', access: 'full' }))
  })

  it('resets a PIN only after asking, then shows the new link', async () => {
    const confirm = vi.spyOn(window, 'confirm').mockReturnValueOnce(false).mockReturnValueOnce(true)
    api.resetPerson.mockResolvedValue(issuedFor({ ...MARK, state: 'waiting' }))
    renderPage()
    const mark = await card('Mark')

    fireEvent.click(mark.getByRole('button', { name: 'Reset PIN' }))
    expect(confirm).toHaveBeenCalledWith(expect.stringContaining('signed out everywhere'))
    expect(api.resetPerson).not.toHaveBeenCalled()

    fireEvent.click(mark.getByRole('button', { name: 'Reset PIN' }))
    await waitFor(() => expect(api.resetPerson).toHaveBeenCalledWith(MARK.id))
    expect(await screen.findByRole('dialog')).not.toBeNull()
  })

  it('pauses and resumes', async () => {
    api.pausePerson.mockResolvedValue({ ...MARK, state: 'paused' })
    api.resumePerson.mockResolvedValue({ ...PAT, state: 'active' })
    renderPage()
    fireEvent.click((await card('Mark')).getByRole('button', { name: 'Pause' }))
    await waitFor(() => expect(api.pausePerson).toHaveBeenCalledWith(MARK.id))
    expect(await (await card('Mark')).findByText('Paused')).not.toBeNull()
    fireEvent.click((await card('Pat')).getByRole('button', { name: 'Resume' }))
    await waitFor(() => expect(api.resumePerson).toHaveBeenCalledWith(PAT.id))
  })

  it('changes access and keeping the shelves', async () => {
    api.changePerson.mockResolvedValue(MARK)
    renderPage()
    const mark = await card('Mark')
    fireEvent.click(mark.getByRole('checkbox', { name: /Keeps the shelves/ }))
    await waitFor(() => expect(api.changePerson).toHaveBeenCalledWith(MARK.id, { keepsShelves: false }))
    fireEvent.click(mark.getByRole('button', { name: 'Member' }))
    await waitFor(() => expect(api.changePerson).toHaveBeenCalledWith(MARK.id, { access: 'member' }))
  })

  it("sets a member's assistant limits within the house maximum", async () => {
    api.setAssistantLimits.mockResolvedValue({ ...SAM, assistantLimits: { dailyMessageCap: 20, dailyCostCapUsd: '1.50' } })
    renderPage()
    const sam = await card('Sam')
    expect(sam.getByText('At most 200 assistant calls and $10.00 a day.')).not.toBeNull()
    fireEvent.change(sam.getByLabelText('Assistant calls'), { target: { value: '20' } })
    fireEvent.change(sam.getByLabelText('Dollars'), { target: { value: '1.50' } })
    fireEvent.click(sam.getByRole('button', { name: 'Save limits' }))
    await waitFor(() =>
      expect(api.setAssistantLimits).toHaveBeenCalledWith(SAM.id, { dailyMessageCap: 20, dailyCostCapUsd: '1.50' }),
    )
    // Full access sets their own, so Mark has no such form.
    expect((await card('Mark')).queryByLabelText('Assistant calls')).toBeNull()
  })

  it("says the API's refusal when a change is refused", async () => {
    const { ApiError } = await import('@/lib/api')
    api.pausePerson.mockRejectedValue(new ApiError('The People screen never changes an admin.', 403))
    renderPage()
    fireEvent.click((await card('Mark')).getByRole('button', { name: 'Pause' }))
    expect(await (await card('Mark')).findByRole('alert')).not.toBeNull()
  })
})

describe('Remove and erase — AS6 (PV59-03)', () => {
  const PLAN: ErasePlan = {
    personId: PAT.id,
    displayName: 'Pat',
    access: 'member',
    lines: [
      { table: 'profiles', effect: 'deleted', count: 1, others: 0, label: 'their account' },
      { table: 'watch_log', effect: 'deleted', count: 774, others: 0, label: 'watches' },
      { table: 'cinema_trip_invitees', effect: 'deleted', count: 3, others: 2, label: 'cinema trip invitations' },
      { table: 'assigned_reviews', effect: 'reassigned', count: 1, others: 0, label: 'collection question' },
      { table: 'loans', effect: 'renamed', count: 2, others: 0, label: 'loans to them' },
      { table: 'collection_items', effect: 'unlinked', count: 1, others: 0, label: 'copy they added' },
    ],
    total: 782,
    blockers: [],
    fingerprint: '0123456789abcdef',
  }

  it('is offered only for a paused person, never for an admin or someone active', async () => {
    renderPage()
    expect((await card('Pat')).getByRole('button', { name: 'Remove and erase…' })).not.toBeNull()
    for (const name of ['Craig', 'Mark', 'Sam']) {
      expect((await card(name)).queryByRole('button', { name: 'Remove and erase…' })).toBeNull()
    }
  })

  it('shows the dry run per table, and erases only once their name is typed', async () => {
    api.fetchErasePlan.mockResolvedValue(PLAN)
    api.erasePerson.mockResolvedValue({ personId: PAT.id, access: 'member', lines: PLAN.lines, total: PLAN.total })
    renderPage()
    fireEvent.click((await card('Pat')).getByRole('button', { name: 'Remove and erase…' }))
    const dialog = within(await screen.findByRole('dialog', { name: 'Remove and erase Pat' }))
    expect(await dialog.findByText('774 watches')).not.toBeNull()
    expect(dialog.getByText('their account')).not.toBeNull()
    expect(dialog.getByText('3 cinema trip invitations (2 of them other people’s)')).not.toBeNull()
    expect(within(dialog.getByRole('region', { name: 'Moved to you' })).getByText('1 collection question')).not.toBeNull()
    expect(within(dialog.getByRole('region', { name: 'Their name replaced with “Someone who left”' })).getByText('2 loans to them')).not.toBeNull()
    expect(within(dialog.getByRole('region', { name: 'Kept, without their name' })).getByText('1 copy they added')).not.toBeNull()
    expect(api.fetchErasePlan).toHaveBeenCalledWith(PAT.id)

    const button = dialog.getByRole('button', { name: 'Erase Pat' }) as HTMLButtonElement
    expect(button.disabled).toBe(true)
    fireEvent.change(dialog.getByLabelText('Type their name to confirm'), { target: { value: 'pa' } })
    expect(button.disabled).toBe(true)
    fireEvent.change(dialog.getByLabelText('Type their name to confirm'), { target: { value: ' pat ' } })
    expect(button.disabled).toBe(false)
    fireEvent.click(button)

    await waitFor(() =>
      expect(api.erasePerson).toHaveBeenCalledWith(PAT.id, { confirmName: ' pat ', fingerprint: PLAN.fingerprint }),
    )
    expect(await screen.findByText('Pat was erased: 778 rows deleted, 1 moved to you.')).not.toBeNull()
    expect(screen.queryByRole('article', { name: 'Pat' })).toBeNull()
    expect(screen.queryByRole('dialog')).toBeNull()
  })

  it('says what stops it, and offers no erase while it does', async () => {
    api.fetchErasePlan.mockResolvedValue({
      ...PLAN,
      blockers: ['1 disc is lent to them or asked for. Close it on Loans first, so the app still knows where each disc is.'],
    })
    renderPage()
    fireEvent.click((await card('Pat')).getByRole('button', { name: 'Remove and erase…' }))
    const dialog = within(await screen.findByRole('dialog', { name: 'Remove and erase Pat' }))
    expect(await dialog.findByText(/^1 disc is lent to them or asked for\./)).not.toBeNull()
    expect(dialog.queryByRole('button', { name: 'Erase Pat' })).toBeNull()
    expect(dialog.queryByLabelText('Type their name to confirm')).toBeNull()
  })

  it("reads the counts again when the API refuses a changed plan", async () => {
    const { ApiError } = await import('@/lib/api')
    api.fetchErasePlan.mockResolvedValue(PLAN)
    api.erasePerson.mockRejectedValue(
      new ApiError('What the app holds of them changed since you looked. Look again.', 409),
    )
    renderPage()
    fireEvent.click((await card('Pat')).getByRole('button', { name: 'Remove and erase…' }))
    const dialog = within(await screen.findByRole('dialog', { name: 'Remove and erase Pat' }))
    fireEvent.change(await dialog.findByLabelText('Type their name to confirm'), { target: { value: 'Pat' } })
    fireEvent.click(dialog.getByRole('button', { name: 'Erase Pat' }))
    expect(await dialog.findByText('What the app holds of them changed since you looked. Look again.')).not.toBeNull()
    await waitFor(() => expect(api.fetchErasePlan).toHaveBeenCalledTimes(2))
    expect(screen.getByRole('article', { name: 'Pat' })).not.toBeNull()
  })
})
