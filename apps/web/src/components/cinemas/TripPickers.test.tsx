// @vitest-environment happy-dom
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { cleanup, fireEvent, render, screen, within } from '@testing-library/react'
import { useState } from 'react'
import { afterEach, describe, expect, it, vi } from 'vitest'

import { FOLD_OVER, pickableTimes, type TripTimesStart } from '@/lib/cinema-trips'
import { detailFixture, ODEON, showingFixture, VUE } from '@/pages/cinema-films-fixture'

vi.mock('@/lib/api', () => ({ fetchProfilePhoto: () => Promise.resolve(null) }))
import { PeoplePicker, TripTimes } from './TripPickers'

// Tue 3 Nov 2026, as the film page's fixture has it.
const TODAY = '2026-11-03'
const at = (day: number, time: string) => `2026-11-${String(day).padStart(2, '0')}T${time}:00Z`
/** A film with these times: [cinema, day in November, time]. */
const film = (...times: [string, number, string][]) =>
  pickableTimes({ ...detailFixture(), showings: times.map(([venue, day, time], n) => showingFixture(n + 20, venue, at(day, time))) }, 0)

function Picker({ days, start = { day: null } }: { days: ReturnType<typeof film>; start?: TripTimesStart }) {
  const [selected, setSelected] = useState<string | null>(null)
  return <><TripTimes days={days} today={TODAY} start={start} selected={selected} onSelect={setSelected} /><output>{selected}</output></>
}
const times = () => screen.queryAllByRole('button', { name: / at (Vue|ODEON)/ }).map((chip) => chip.getAttribute('aria-label')?.split(',')[0])
const button = (name: string | RegExp) => screen.getByRole('button', { name })

afterEach(cleanup)

describe('picking one time (AL1, #422)', () => {
  it('opens on a day’s evening, says how many each choice holds, and widens to the whole day', () => {
    render(<Picker days={film([VUE, 3, '11:00'], [VUE, 3, '19:30'], [ODEON, 3, '17:00'], [ODEON, 4, '20:00'])} />)
    expect(screen.getByRole('button', { name: 'Tue 3 Nov' }).getAttribute('aria-pressed')).toBe('true')
    expect(button('Evening · 2').getAttribute('aria-pressed')).toBe('true')
    expect(times().sort()).toEqual(['17:00 at ODEON Kilmarnock', '19:30 at Vue Glasgow St Enoch'])
    fireEvent.click(button('All day · 3'))
    expect(times()).toContain('11:00 at Vue Glasgow St Enoch')
    // The next day has evening times only: nothing to choose between, so no choice is drawn.
    fireEvent.click(button('Wed 4 Nov'))
    expect(times()).toEqual(['20:00 at ODEON Kilmarnock'])
    expect(screen.queryByRole('group', { name: 'Time of day' })).toBeNull()
  })

  it('shows the whole of a day with no evening, and says so', () => {
    render(<Picker days={film([VUE, 3, '11:00'], [ODEON, 3, '13:15'])} />)
    expect(times()).toEqual(['11:00 at Vue Glasgow St Enoch', '13:15 at ODEON Kilmarnock'])
    expect(screen.getByText('Nothing in the evening, so this is the whole day.')).toBeTruthy()
  })

  it('opens on the day asked for, and on the film’s first when that day has none', () => {
    const days = film([VUE, 3, '19:00'], [VUE, 6, '19:00'])
    const { unmount } = render(<Picker days={days} start={{ day: '2026-11-06' }} />)
    expect(button('Fri 6 Nov').getAttribute('aria-pressed')).toBe('true')
    unmount()
    render(<Picker days={days} start={{ day: '2026-11-05' }} />)
    expect(button('Tue 3 Nov').getAttribute('aria-pressed')).toBe('true')
  })

  it('puts the trip’s own cinema first, and opens a matinée on the whole day', () => {
    render(<Picker days={film([VUE, 3, '14:00'], [ODEON, 3, '14:30'], [VUE, 3, '20:00'])} start={{ day: TODAY, venueId: ODEON, whole: true }} />)
    expect(button('All day · 3').getAttribute('aria-pressed')).toBe('true')
    expect(times()[0]).toBe('14:30 at ODEON Kilmarnock')
  })

  it('keeps what is picked while another day is looked at', () => {
    render(<Picker days={film([VUE, 3, '19:00'], [VUE, 4, '19:00'])} />)
    fireEvent.click(button(/^19:00 at Vue/))
    const picked = screen.getByRole('status').textContent
    expect(picked).toBeTruthy()
    fireEvent.click(button('Wed 4 Nov'))
    expect(button(/^19:00 at Vue/).getAttribute('aria-pressed')).toBe('false')
    expect(screen.getByRole('status').textContent).toBe(picked)
  })

  it('folds a crowded evening to a row a cinema, with the trip’s own already open', () => {
    const crowd = (venue: string, count: number) => Array.from({ length: count }, (_, n) => [venue, 3, `${String(17 + Math.floor(n / 4))}:${String((n % 4) * 15).padStart(2, '0')}`] as [string, number, string])
    render(<Picker days={film(...crowd(VUE, 12), ...crowd(ODEON, FOLD_OVER - 11))} start={{ day: TODAY, venueId: ODEON }} />)
    const vue = button(/^Vue Glasgow St Enoch/)
    expect(vue.getAttribute('aria-expanded')).toBe('false')
    expect(within(vue).getByText('12 times, 17:00 to 19:45')).toBeTruthy()
    expect(button(/^ODEON Kilmarnock/).getAttribute('aria-expanded')).toBe('true')
    expect(times().every((name) => name?.endsWith('ODEON Kilmarnock'))).toBe(true)
    fireEvent.click(vue)
    expect(times().filter((name) => name?.endsWith('Vue Glasgow St Enoch'))).toHaveLength(12)
    // One fewer and it fits: every time is drawn.
    cleanup()
    render(<Picker days={film(...crowd(VUE, 12), ...crowd(ODEON, FOLD_OVER - 12))} />)
    expect(times()).toHaveLength(FOLD_OVER)
  })

  it('says when there is nothing left to pick', () => {
    render(<Picker days={[]} />)
    expect(screen.getByText('No other confirmed times are listed for this film now.')).toBeTruthy()
  })
})

describe('picking people', () => {
  it('ticks nobody to begin with, and each box keeps the person’s name alone', () => {
    const onChange = vi.fn()
    const people = [{ profileId: 'a', displayName: 'Mark', isYou: false, lastWatchedOn: null }, { profileId: 'b', displayName: 'Sam', isYou: false, lastWatchedOn: '2024-03-12' }]
    render(<QueryClientProvider client={new QueryClient()}><PeoplePicker people={people} chosen={new Set(['b'])} onChange={onChange} seenKnown /></QueryClientProvider>)
    const mark = screen.getByRole('checkbox', { name: 'Mark' })
    expect((mark as HTMLInputElement).checked).toBe(false)
    expect((screen.getByRole('checkbox', { name: 'Sam' }) as HTMLInputElement).checked).toBe(true)
    expect(document.getElementById(mark.getAttribute('aria-describedby') ?? '')?.textContent).toBe('Not seen')
    fireEvent.click(mark)
    expect(onChange).toHaveBeenCalledWith(new Set(['b', 'a']))
  })
})
