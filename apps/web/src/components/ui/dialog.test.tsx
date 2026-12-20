// @vitest-environment happy-dom
import { useState } from 'react'
import { cleanup, fireEvent, render, screen } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'

import { Dialog } from './dialog'

afterEach(cleanup)

/** A page with a sheet over it, which passes a new `onClose` each time it draws, as callers do. */
function Page({ onClosed = () => {} }: { onClosed?: (news: number) => void }) {
  const [open, setOpen] = useState(false)
  const [news, setNews] = useState(0)
  return (
    <>
      <button type="button" onClick={() => setOpen(true)}>Open</button>
      <button type="button" onClick={() => setNews(news + 1)}>Something happens</button>
      <Dialog open={open} onClose={() => { onClosed(news); setOpen(false) }} label="A sheet">
        <p>News: {news}</p>
        <input aria-label="Search" />
      </Dialog>
    </>
  )
}

describe('Dialog', () => {
  it('leaves the focus where it is while the page behind it draws again (AL4, #422)', () => {
    // Somebody typing in "Add a film" lost the box, and on a phone the keyboard, each time the
    // night was read again: a film dealt, somebody else's pick, once a minute besides.
    render(<Page />)
    fireEvent.click(screen.getByRole('button', { name: 'Open' }))
    const search = screen.getByLabelText('Search')
    search.focus()

    fireEvent.click(screen.getByText('Something happens'))

    expect(screen.getByText('News: 1')).not.toBeNull()
    expect(document.activeElement).toBe(search)
  })

  it('takes the focus as it opens, and gives it back to what opened it', () => {
    render(<Page />)
    const opener = screen.getByRole('button', { name: 'Open' })
    opener.focus()
    fireEvent.click(opener)
    expect(document.activeElement).toBe(screen.getByRole('dialog', { name: 'A sheet' }))

    fireEvent.click(screen.getByText('Something happens'))
    fireEvent.keyDown(document, { key: 'Escape' })

    expect(screen.queryByRole('dialog')).toBeNull()
    expect(document.activeElement).toBe(opener)
  })

  it('closes with the page as it is now, not as it was when it opened', () => {
    const onClosed = vi.fn()
    render(<Page onClosed={onClosed} />)
    fireEvent.click(screen.getByRole('button', { name: 'Open' }))
    fireEvent.click(screen.getByText('Something happens'))

    fireEvent.keyDown(document, { key: 'Escape' })

    expect(onClosed.mock.calls).toEqual([[1]])
  })
})
