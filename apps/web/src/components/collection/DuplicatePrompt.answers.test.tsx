// @vitest-environment happy-dom
import { cleanup, fireEvent, render, screen } from '@testing-library/react'
import { MemoryRouter } from 'react-router'
import { afterEach, describe, expect, it, vi } from 'vitest'

import DuplicatePrompt from './DuplicatePrompt'
import type { DuplicateCheck, DuplicateReason } from '@/lib/api'

/** Heat holds a Blu-ray copy; the disc in hand is a 4K. */
const owningBluRay: DuplicateCheck = {
  movieId: '3f2504e0-4f89-11d3-9a0c-0305e82c3302',
  movieTitle: 'Heat',
  isDuplicate: true,
  existingCopies: [
    {
      id: '3f2504e0-4f89-11d3-9a0c-0305e82c3303',
      formats: ['blu_ray'],
      locationLabel: 'Back 6th',
      condition: 'good',
    },
  ],
  isUpgrade: true,
  bestFormatOwned: 'blu_ray',
  barcodeCopy: null,
  maybeOwned: null,
}

afterEach(() => {
  cleanup()
})

describe('DuplicatePrompt — #408, its buttons answer and never save', () => {
  it('only answers: a choice is held for Add, and nothing here saves the disc (#408)', () => {
    // 13 Dec: each answer used to be the save too, so a scanned 4K of a film owned on Blu-ray
    // went in before its place could be chosen.
    const onChoose = vi.fn()
    const onCancel = vi.fn()
    const view = (choice: DuplicateReason) => (
      <MemoryRouter>
        <DuplicatePrompt duplicate={owningBluRay} choice={choice} onChoose={onChoose} onCancel={onCancel} />
      </MemoryRouter>
    )
    const { rerender } = render(view('another_copy'))
    expect(screen.getByRole('group', { name: 'An upgrade, or a separate copy?' })).not.toBeNull()

    fireEvent.click(screen.getByRole('button', { name: 'This is an upgrade' }))
    expect(onChoose).toHaveBeenLastCalledWith('upgrade')
    rerender(view('upgrade'))
    expect(screen.getByRole('button', { name: 'This is an upgrade' }).getAttribute('aria-pressed')).toBe('true')
    expect(screen.getByRole('button', { name: 'A separate copy' }).getAttribute('aria-pressed')).toBe('false')
    expect(screen.getByText('Say where it lives below, then Add. Its page opens next, to list the older disc for sale.')).not.toBeNull()

    fireEvent.click(screen.getByRole('button', { name: 'A separate copy' }))
    expect(onChoose).toHaveBeenLastCalledWith('another_copy')
    expect(onCancel).not.toHaveBeenCalled()
    // The prompt has no way to save: its only buttons answer, or cancel.
    expect(screen.getAllByRole('button').map((button) => button.textContent)).toEqual([
      'This is an upgrade',
      'A separate copy',
      'Cancel',
    ])
  })
})
