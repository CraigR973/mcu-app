// @vitest-environment happy-dom
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { cleanup, fireEvent, render, screen, within } from '@testing-library/react'
import { renderToStaticMarkup } from 'react-dom/server'
import { afterEach, describe, expect, it, vi } from 'vitest'

import CopyForm, { EMPTY_COPY } from './CopyForm'
import type { CollectionFacets, CollectionItemFields } from '@/lib/api'

function markup(value: CollectionItemFields, facets?: CollectionFacets) {
  // A fresh client per render so one test's cache cannot decide another's output.
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } })
  if (facets) client.setQueryData(['facets'], facets)
  return renderToStaticMarkup(
    <QueryClientProvider client={client}>
      <CopyForm value={value} onChange={() => {}} />
    </QueryClientProvider>,
  )
}

function renderForm(value: CollectionItemFields, facets?: CollectionFacets, extra: Partial<React.ComponentProps<typeof CopyForm>> = {}) {
  // Fresh for the whole test, so the form reads the facets given rather than fetching them.
  const client = new QueryClient({ defaultOptions: { queries: { retry: false, staleTime: Infinity } } })
  if (facets) client.setQueryData(['facets'], facets)
  const onChange = vi.fn()
  render(
    <QueryClientProvider client={client}>
      <CopyForm value={value} onChange={onChange} {...extra} />
    </QueryClientProvider>,
  )
  return onChange
}

function facetsWith(sections: CollectionFacets['sections'], allSections: string[]): CollectionFacets {
  return { sections, unsectionedItemCount: 0, decades: [], undatedMovieCount: 0, discsWithSpecs: 0, allSections }
}

describe('CopyForm', () => {
  it('offers §3.2’s editable fields — location, format, notes, condition and price', () => {
    // AI4 (#406): format and place show; the rest fold under "More details", which a copy
    // with any detail opens by itself.
    const folded = markup(EMPTY_COPY)
    expect(folded).toContain('Formats')
    expect(folded).toContain('4K UHD')
    expect(folded).toContain('Blu-ray')
    expect(folded).toContain('Where it lives')
    expect(folded).toContain('More details')
    expect(folded).toContain('Condition, edition, price, where bought, notes')
    expect(folded).not.toContain('Price paid')

    const html = markup({ ...EMPTY_COPY, notes: 'Signed' })
    expect(html).toContain('Condition')
    // Batch U2: the copy's edition, and the spreadsheet's grouping under its own name. The
    // grouping was labelled "Collector edition" until editions had a field of their own.
    expect(html).toContain('Edition')
    expect(html).toContain('Sub-category')
    expect(html).not.toContain('Collector edition')
    expect(html).toContain('Price paid')
    expect(html).toContain('Notes')
  })

  it('falls back to a free-text location when no section is chosen', () => {
    // The facets query has not resolved here, so there are no section chips — the form
    // must still be usable, because "somewhere the vocabulary does not cover" is a real
    // answer for two of the 1,857 rows.
    const html = markup(EMPTY_COPY)

    expect(html).toContain('Location')
    expect(html).toContain('Front 2nd shelf')
  })

  it('reveals the playback note only once an issue is flagged (§3.11)', () => {
    expect(markup(EMPTY_COPY)).not.toContain('Freezes about an hour in')
    expect(markup({ ...EMPTY_COPY, hasPlaybackIssues: true })).toContain(
      'Freezes about an hour in',
    )
  })

  it('marks the chosen formats as pressed so a combo pack reads correctly', () => {
    const html = markup({ ...EMPTY_COPY, formats: ['4k_uhd', 'download'] })
    // Three of the four are unpressed; the two chosen are not.
    expect(html.match(/aria-pressed="true"/g)).toHaveLength(2)
  })

  it('holds the edition it is given, and caps it at the column’s 100 characters — Batch U2', () => {
    const html = markup({ ...EMPTY_COPY, edition: 'Zavvi Exclusive SteelBook' })

    expect(html).toContain('value="Zavvi Exclusive SteelBook"')
    expect(html).toContain('maxLength="100"')
    expect(EMPTY_COPY.edition).toBeNull()
  })

  it('will not offer a purchase date in the future', () => {
    const today = new Date().toISOString().slice(0, 10)
    expect(markup({ ...EMPTY_COPY, purchaseSource: 'Fopp' })).toContain(`max="${today}"`)
  })

  it('offers every section, including one with no disc yet — Batch V4', () => {
    // Craig's house held nothing when it was added; a picker built from the places that
    // hold a disc could never offer it.
    renderForm(
      EMPTY_COPY,
      facetsWith([{ section: 'Front', movieCount: 1, itemCount: 1, shelves: [] }], ['Front', 'Back', "Craig's house"]),
    )
    const sections = screen.getByRole('group', { name: 'Section' })

    expect(within(sections).getByRole('button', { name: "Craig's house" })).not.toBeNull()
    expect(within(sections).getByRole('button', { name: 'Back' })).not.toBeNull()
  })

  it('offers the places that hold a disc when an older cached answer has no vocabulary', () => {
    renderForm(EMPTY_COPY, facetsWith([{ section: 'Front', movieCount: 1, itemCount: 1, shelves: [] }], []))
    const sections = screen.getByRole('group', { name: 'Section' })

    expect(within(sections).getByRole('button', { name: 'Front' })).not.toBeNull()
    expect(sections.textContent).not.toContain('Craig')
  })

  it('shows a disc already in Craig’s house as chosen, with no shelf picker', () => {
    renderForm(
      { ...EMPTY_COPY, section: "Craig's house", location: "Craig's house" },
      facetsWith([{ section: "Craig's house", movieCount: 1, itemCount: 1, shelves: [] }], ['Front', "Craig's house"]),
    )

    expect(screen.getByRole('button', { name: "Craig's house" }).getAttribute('aria-pressed')).toBe('true')
    expect(screen.queryByRole('button', { name: 'Any shelf' })).toBeNull()
  })

  it('drops the old text when the shelf changes, as it does for a new section', () => {
    // Mark's 12 Angry Men, 13 Oct: the shelf went from 3rd to 4th and "Front 3rd shelf"
    // stayed, so the film page showed both places.
    const onChange = renderForm(
      { ...EMPTY_COPY, formats: ['blu_ray'], section: 'Front', shelf: '3rd', location: 'Front 3rd shelf' },
      facetsWith(
        [{ section: 'Front', movieCount: 2, itemCount: 2, shelves: [
          { shelf: '3rd', movieCount: 1, itemCount: 1 },
          { shelf: '4th', movieCount: 1, itemCount: 1 },
        ] }],
        ['Front'],
      ),
    )

    expect(screen.getByRole('button', { name: '3rd shelf' }).getAttribute('aria-pressed')).toBe('true')
    fireEvent.click(screen.getByRole('button', { name: '4th shelf' }))

    expect(onChange).toHaveBeenCalledWith(expect.objectContaining({ section: 'Front', shelf: '4th', location: null }))
  })

  const LOUNGE_FACETS: CollectionFacets = facetsWith(
    [
      {
        section: 'Lounge',
        movieCount: 96,
        itemCount: 96,
        shelfNoun: 'side',
        shelves: [
          { shelf: 'Left', label: 'Left hand side', movieCount: 0, itemCount: 0 },
          { shelf: 'Right', label: 'Right hand side', movieCount: 96, itemCount: 96 },
        ],
      },
    ],
    ['Front', 'Lounge', 'Garage'],
  )

  it('offers the Lounge’s two sides as a picker, not a box to type in — Mark, 14 Oct', () => {
    renderForm({ ...EMPTY_COPY, section: 'Lounge' }, LOUNGE_FACETS)
    const sides = screen.getByRole('group', { name: 'Side' })

    expect(within(sides).getByRole('button', { name: 'Left hand side' }).textContent).toBe('Left')
    expect(within(sides).getByRole('button', { name: 'Right hand side' }).textContent).toBe('Right')
    expect(within(sides).getByRole('button', { name: 'Any side' }).getAttribute('aria-pressed')).toBe('true')
    expect(screen.queryByRole('textbox', { name: 'Location' })).toBeNull()
  })

  it('picking a side drops the old text, so the API writes the side’s own', () => {
    const onChange = renderForm(
      { ...EMPTY_COPY, formats: ['4k_uhd'], section: 'Lounge', shelf: null, location: 'Lounge' },
      LOUNGE_FACETS,
    )

    fireEvent.click(screen.getByRole('button', { name: 'Right hand side' }))

    expect(onChange).toHaveBeenCalledWith(expect.objectContaining({ section: 'Lounge', shelf: 'Right', location: null }))
  })

  it('asks for detail, not a whole place, once a section without shelves is chosen', () => {
    const html = markup({ ...EMPTY_COPY, section: 'Garage' }, LOUNGE_FACETS)

    expect(html).toContain('Anything more, e.g. top row')
    expect(html).not.toContain('Front 2nd shelf')
  })

  it('names shelves as before when an older cached answer has no labels', () => {
    renderForm(
      { ...EMPTY_COPY, section: 'Front' },
      facetsWith([{ section: 'Front', movieCount: 1, itemCount: 1, shelves: [{ shelf: '2nd', movieCount: 1, itemCount: 1 }] }], ['Front']),
    )

    expect(screen.getByRole('button', { name: '2nd shelf' })).not.toBeNull()
    expect(screen.getByRole('button', { name: 'Any shelf' })).not.toBeNull()
  })
})

// AI4 (#406): format and place in a few taps, the shelf row holding its place.
describe('CopyForm places — AI4', () => {
  const MANY = facetsWith(
    [
      { section: 'Front', movieCount: 2, itemCount: 2, shelves: [{ shelf: '1st', movieCount: 1, itemCount: 1 }] },
      { section: 'Garage', movieCount: 1, itemCount: 1, shelves: [] },
    ],
    ['Front', 'Back', 'Lounge', 'Garage', 'Digital', 'Top Big Cabinet', 'Black Box', "Craig's house"],
  )

  it('keeps the shelf row one 44 px row whichever section is chosen, so nothing below moves', () => {
    const { container: withShelves } = render(
      <QueryClientProvider client={(() => { const c = new QueryClient({ defaultOptions: { queries: { staleTime: Infinity } } }); c.setQueryData(['facets'], MANY); return c })()}>
        <CopyForm value={{ ...EMPTY_COPY, section: 'Front' }} onChange={() => {}} />
      </QueryClientProvider>,
    )
    const shelfRow = within(withShelves).getByRole('group', { name: 'Shelf' }).parentElement
    expect(shelfRow?.className).toContain('h-11')
    cleanup()

    renderForm({ ...EMPTY_COPY, section: 'Garage' }, MANY)
    expect(screen.getByRole('textbox', { name: 'Location' }).parentElement?.className).toContain('h-11')
  })

  it('shows five sections and the rest behind More…, and all of them when one further down is chosen', () => {
    renderForm(EMPTY_COPY, MANY)
    expect(screen.queryByRole('button', { name: 'Black Box' })).toBeNull()
    fireEvent.click(screen.getByRole('button', { name: 'More…' }))
    expect(screen.getByRole('button', { name: 'Black Box' })).not.toBeNull()
    cleanup()

    renderForm({ ...EMPTY_COPY, section: 'Black Box' }, MANY)
    expect(screen.getByRole('button', { name: 'Black Box' }).getAttribute('aria-pressed')).toBe('true')
    expect(screen.queryByRole('button', { name: 'More…' })).toBeNull()
  })

  it('tapping the chosen section again leaves the place to be typed', () => {
    const onChange = renderForm({ ...EMPTY_COPY, section: 'Garage', location: 'top row' }, MANY)

    fireEvent.click(screen.getByRole('button', { name: 'Garage' }))

    expect(onChange).toHaveBeenCalledWith(expect.objectContaining({ section: null, shelf: null, location: 'top row' }))
  })

  it('folds the details until asked, and says where the page’s format and place came from', () => {
    renderForm({ ...EMPTY_COPY, formats: ['blu_ray'] }, MANY, {
      formatNote: 'Ticked from the shop listings. Tick two only for a combo pack.',
      placeNote: 'Same place as your last disc.',
    })

    expect(screen.getByText('Ticked from the shop listings. Tick two only for a combo pack.')).not.toBeNull()
    expect(screen.getByText('Same place as your last disc.')).not.toBeNull()
    const more = screen.getByRole('button', { name: /More details/ })
    expect(more.getAttribute('aria-expanded')).toBe('false')
    expect(screen.queryByRole('textbox', { name: 'Edition' })).toBeNull()
    fireEvent.click(more)
    expect(screen.getByRole('textbox', { name: 'Edition' })).not.toBeNull()
  })
})

// AE1 (#355, point 10): a new copy is never silently a Blu-ray.
describe('CopyForm formats — AE1', () => {
  it('starts a new copy with no format chosen, and says to choose one', () => {
    expect(EMPTY_COPY.formats).toEqual([])
    const html = markup(EMPTY_COPY)
    expect(html.match(/aria-pressed="true"/g)).toBeNull()
    expect(html).toContain('Choose the format of this copy.')
  })

  it('says what is missing, as an alert, after a save without a format', () => {
    const client = new QueryClient({ defaultOptions: { queries: { retry: false } } })
    render(
      <QueryClientProvider client={client}>
        <CopyForm value={EMPTY_COPY} onChange={() => {}} formatsMissing />
      </QueryClientProvider>,
    )
    expect(screen.getByRole('alert').textContent).toBe('Choose a format: 4K UHD, Blu-ray, DVD or Digital.')
  })

  it('drops the alert once a format is chosen, and says two discs means one box', () => {
    const client = new QueryClient({ defaultOptions: { queries: { retry: false } } })
    render(
      <QueryClientProvider client={client}>
        <CopyForm value={{ ...EMPTY_COPY, formats: ['blu_ray'] }} onChange={() => {}} formatsMissing />
      </QueryClientProvider>,
    )
    expect(screen.queryByRole('alert')).toBeNull()
    expect(screen.getByText('Pick two discs only when one box holds both, such as a 4K and Blu-ray combo pack.')).not.toBeNull()
  })
})

afterEach(() => cleanup())
