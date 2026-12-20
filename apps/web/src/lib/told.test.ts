import { describe, expect, it } from 'vitest'
import type { Told } from '@mcu/shared'

import { toldLine, untold, untoldOnNight, untoldOnTrip } from './told'

const now = Date.parse('2026-12-19T20:30:00Z')
const told = (changes: Partial<Told>): Told => ({ state: 'told', at: null, why: null, ...changes })
const missed = (why: Told['why']) => told({ state: 'notTold', why })
const held = (why: Told['why'], at: string) => told({ state: 'held', why, at })

describe('whether somebody has been told (AL3, #422)', () => {
  it('says when, in UK time, and the day once it was not today', () => {
    expect(toldLine(told({ at: '2026-12-19T20:26:00Z' }), now)).toBe('Told just now')
    expect(toldLine(told({ at: '2026-12-19T20:14:00Z' }), now)).toBe('Told 20:14')
    expect(toldLine(told({ at: '2026-12-18T20:14:00Z' }), now)).toBe('Told 18 Dec')
    // Eight in the evening in London, in July, is seven UTC.
    expect(toldLine(told({ at: '2026-07-01T19:00:00Z' }), Date.parse('2026-07-01T20:00:00Z'))).toBe('Told 20:00')
  })

  it('says until when it is held, and plainly when nothing has reached them', () => {
    expect(toldLine(held('quietHours', '2026-12-20T07:00:00Z'), now)).toBe('Held until 07:00')
    // A page left open past the hour, before anything has gone.
    expect(toldLine(held('quietHours', '2026-12-20T07:00:00Z'), Date.parse('2026-12-20T07:30:00Z'))).toBe('Not told yet')
    expect(toldLine(missed('noPhone'), now)).toBe('Not told yet')
  })

  it('counts a held person as not told: the link reaches them sooner', () => {
    expect(untold(missed('noPhone'))).toBe(true)
    expect(untold(held('quietHours', '2026-12-20T07:00:00Z'))).toBe(true)
    expect(untold(told({ at: '2026-12-19T20:14:00Z' }))).toBe(false)
    expect(untold(null)).toBe(false)
    expect(untold(undefined)).toBe(false)
  })

  it('says why, and to send the link, on a movie night', () => {
    expect(untoldOnNight(missed('noPhone'), 'Sam')).toBe('Sam has no phone set up for notifications, so the app can’t reach them. Send the link yourself and they’ll land on this night.')
    expect(untoldOnNight(missed('switchedOff'), 'Sam')).toBe('Sam has these notifications switched off, so the app can’t reach them. Send the link yourself and they’ll land on this night.')
    expect(untoldOnNight(missed('cannotReach'), 'Sam')).toBe('The app couldn’t reach Sam. Send the link yourself and they’ll land on this night.')
    expect(untoldOnNight(missed('waiting'), 'Sam')).toBe('The app hasn’t managed to send it yet. Send the link yourself and they’ll land on this night.')
    // After they end, not as they do: what was held waits for the next job that sends.
    expect(untoldOnNight(held('quietHours', '2026-12-20T07:00:00Z'), 'Sam')).toBe('Sam’s quiet hours run until 07:00, and the app tells them after that. Send the link yourself if it can’t wait.')
    // AL4 (#422): not held, as by morning the evening would be over.
    expect(untoldOnNight(missed('quietHours'), 'Sam')).toBe('It was Sam’s quiet hours, so the app didn’t send it. Send the link yourself and they’ll land on this night.')
    expect(untoldOnNight(missed('dailyRoundUp'), 'Sam')).toBe('Sam gets notifications once a day, too late for this. Send the link yourself and they’ll land on this night.')
    expect(untoldOnNight(held('dailyRoundUp', '2026-12-20T09:00:00Z'), 'Sam')).toBe('Sam gets notifications once a day, next after 09:00. Send the link yourself if it can’t wait.')
  })

  it('says the same on a trip, in one line', () => {
    expect(untoldOnTrip(missed('noPhone'), 'Robin')).toBe('Robin has no phone set up for notifications, so send the link yourself.')
    expect(untoldOnTrip(missed('cannotReach'), 'Robin')).toBe('The app couldn’t reach Robin, so send the link yourself.')
    expect(untoldOnTrip(held('quietHours', '2026-12-20T07:00:00Z'), 'Robin')).toBe('Robin’s quiet hours run until 07:00. Send the link yourself if it can’t wait.')
  })
})
