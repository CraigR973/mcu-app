// @vitest-environment happy-dom
import { cleanup, fireEvent, render, screen } from '@testing-library/react'
import { afterEach, describe, expect, it } from 'vitest'

import { Poster } from './Poster'

afterEach(cleanup)

const picture = (container: HTMLElement) => container.querySelector('img')!

describe('Poster — the box is its own, not the picture’s (#467)', () => {
  it('keeps the same box, styled as its caller asked, when the picture fails', () => {
    const { container } = render(<Poster path="/gone.jpg" title="Quarry Lane" className="w-28 rounded-md border shadow-soft" />)
    const box = container.firstElementChild!
    const before = box.className
    // The ratio and the caller's size are the box's; there is nothing of either on the picture to give way.
    for (const name of ['flex', 'aspect-[2/3]', 'overflow-hidden', 'w-28', 'rounded-md', 'border', 'shadow-soft']) expect(box.classList).toContain(name)
    expect(box.tagName).toBe('SPAN')
    expect(picture(container).className).toBe('w-full min-w-0 object-cover')

    fireEvent.error(picture(container))

    expect(picture(container).getAttribute('src')).toBe('/placeholder-poster.svg')
    expect(container.firstElementChild).toBe(box)
    expect(box.className).toBe(before)
    expect(picture(container).parentElement).toBe(box)
    expect(picture(container).className).toBe('w-full min-w-0 object-cover')
  })

  it('keeps a height its caller fixes', () => {
    const { container } = render(<Poster path={null} title="Quarry Lane" className="h-16 w-11" />)
    expect(container.firstElementChild!.classList).toContain('h-16')
    expect(picture(container).getAttribute('src')).toBe('/placeholder-poster.svg')
  })

  it('names the picture unless the words beside it already do', () => {
    render(<Poster path="/a.jpg" title="Quarry Lane" />)
    expect(screen.getByRole('img', { name: 'Quarry Lane poster' })).toBeTruthy()
    cleanup()
    render(<Poster path="/a.jpg" title="Quarry Lane" decorative />)
    expect(screen.queryByRole('img')).toBeNull()
  })
})
