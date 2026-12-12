import { useId, useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { ChevronDown } from 'lucide-react'

import { Input } from '@/components/ui/input'
import {
  CONDITIONS,
  fetchFacets,
  FORMATS,
  shelfLabel,
  type CollectionItemFields,
  type Condition,
} from '@/lib/api'

interface Props {
  value: CollectionItemFields
  onChange: (value: CollectionItemFields) => void
  disabled?: boolean
  /** AE1: a save was tried with no format chosen, so the formats say so. */
  formatsMissing?: boolean
  /** AI4: what the add page says about a format it ticked ("Ticked from the shop listings."). */
  formatNote?: string | null
  /** AI4: the add page's line under the place. Given (even empty), the line is always there,
   *  so a section chosen moves nothing below it. */
  placeNote?: string | null
}

/** The element a refused save scrolls to, so the person sees what is missing. */
export const FORMATS_FIELD_ID = 'copy-formats'

/** AI4: the sections shown before "More…"; one chosen further down shows them all. */
const FIRST_SECTIONS = 5

function Field({ label, children }: { label: string; children: React.ReactNode }) {
  return (
    <label className="block space-y-1">
      <span className="text-xs font-medium text-muted-foreground">{label}</span>
      {children}
    </label>
  )
}

const selectClass =
  'flex min-h-11 w-full rounded-md border border-input bg-background px-3 py-2 text-sm text-foreground ring-offset-background focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring/30 disabled:opacity-50'

/** One tap chip, as the formats have always been: the same weight pressed or not, so a
 *  choice never re-wraps the row. */
function chipClass(active: boolean): string {
  return `touch-target min-h-11 shrink-0 rounded-md border px-3 py-2 text-sm font-medium transition-colors disabled:opacity-50 ${
    active ? 'border-primary bg-primary text-primary-foreground' : 'border-input bg-background text-muted-foreground hover:text-foreground'
  }`
}

/** Whether any of the folded details holds something, so the edit form opens them. */
function hasDetails(value: CollectionItemFields): boolean {
  return Boolean(
    value.condition ||
      value.edition ||
      value.subCategory ||
      value.notes ||
      value.hasPlaybackIssues ||
      value.playbackNotes ||
      value.purchasePrice ||
      value.purchaseSource ||
      value.purchaseDate,
  )
}

/**
 * The editable fields of one disc — §3.2's "location, format, notes, condition, price"
 * plus §3.11's playback issues.
 *
 * AI4 (#406): format and place are tap chips, and everything else folds under "More details"
 * (open from the start when a copy being edited has any). The shelf row is one row, always
 * there and always the same height: shelf chips that scroll sideways, or a box to type in.
 *
 * The section and shelf chips are built from `GET /collection/facets`, the same source
 * Batch 6's filter bar uses, so the form cannot offer a shelf that does not exist or miss
 * one a new disc has just created. With no section chosen, the box takes the whole place as
 * text, which the API parses with the importer's own `parse_location`.
 *
 * **The sections offered include one with no disc yet** — Batch V4. Craig's house held
 * nothing when it was added, and a picker built from the places that hold a disc could never
 * offer it. `allSections` is the whole vocabulary; an older cached response without it falls
 * back to the populated ones, as the form did before.
 */
export default function CopyForm({ value, onChange, disabled, formatsMissing = false, formatNote, placeNote }: Props) {
  const ids = useId()
  const facetsQuery = useQuery({ queryKey: ['facets'], queryFn: fetchFacets })
  const populated = facetsQuery.data?.sections ?? []
  const allSections = facetsQuery.data?.allSections ?? []
  const sectionNames = allSections.length > 0 ? allSections : populated.map((entry) => entry.section)
  const chosen = populated.find((entry) => entry.section === value.section)
  const shelves = chosen?.shelves ?? []
  // Front and Back have shelves; the Lounge has a left and a right side (Mark, 14 Oct).
  const noun = chosen?.shelfNoun ?? 'shelf'
  const [allShown, setAllShown] = useState(false)
  const chosenIndex = value.section ? sectionNames.indexOf(value.section) : -1
  const showAll = allShown || chosenIndex >= FIRST_SECTIONS || sectionNames.length <= FIRST_SECTIONS + 1
  const shownSections = showAll ? sectionNames : sectionNames.slice(0, FIRST_SECTIONS)
  const [moreOpen, setMoreOpen] = useState(() => hasDetails(value))

  function set<K extends keyof CollectionItemFields>(key: K, next: CollectionItemFields[K]) {
    onChange({ ...value, [key]: next })
  }

  function toggleFormat(code: string) {
    const next = value.formats.includes(code)
      ? value.formats.filter((entry) => entry !== code)
      : [...value.formats, code]
    set('formats', next)
  }

  function chooseSection(next: string) {
    if (next === value.section) {
      // Tapped again: no section, so the box takes the whole place as text. Both normalised
      // columns clear, so the API parses the typed string rather than a chip silently winning.
      onChange({ ...value, section: null, shelf: null })
      return
    }
    onChange({ ...value, section: next, shelf: null, location: null })
  }

  // A new shelf drops the old text, as a new section does: the API composes it again from
  // the chips (Mark's 12 Angry Men, 13 Oct).
  function chooseShelf(next: string | null) {
    onChange({ ...value, shelf: next, location: null })
  }

  const formatHint =
    value.formats.length === 0
      ? 'Choose the format of this copy.'
      : formatNote ?? 'Pick two discs only when one box holds both, such as a 4K and Blu-ray combo pack.'
  const rowIsShelves = Boolean(value.section) && shelves.length > 0
  const rowLabelId = `${ids}-row`
  const locationId = `${ids}-location`

  return (
    <div className="space-y-5">
      <fieldset id={FORMATS_FIELD_ID} aria-describedby={`${FORMATS_FIELD_ID}-hint`} className="scroll-mt-24">
        <legend className="text-xs font-semibold text-foreground">Formats</legend>
        <div className="mt-1.5 flex flex-wrap gap-2">
          {FORMATS.map((format) => {
            const active = value.formats.includes(format.value)
            return (
              <button
                key={format.value}
                type="button"
                disabled={disabled}
                onClick={() => toggleFormat(format.value)}
                aria-pressed={active}
                className={chipClass(active)}
              >
                {format.label}
              </button>
            )
          })}
        </div>
        {/* One box can hold several discs, which is why `formats` is an array. AE1: a new
            copy starts with no format unless one is known, so nothing is saved as Blu-ray
            by default. AI4: the line keeps two lines' room whichever hint it shows, so
            ticking a format moves nothing below it. */}
        {formatsMissing && value.formats.length === 0 ? (
          <p id={`${FORMATS_FIELD_ID}-hint`} role="alert" className="mt-1.5 min-h-8 text-xs font-semibold text-destructive">
            Choose a format: 4K UHD, Blu-ray, DVD or Digital.
          </p>
        ) : (
          <p id={`${FORMATS_FIELD_ID}-hint`} className="mt-1.5 min-h-8 text-xs text-muted-foreground">
            {formatHint}
          </p>
        )}
      </fieldset>

      <fieldset>
        <legend className="text-xs font-semibold text-foreground">Where it lives</legend>
        <div role="group" aria-label="Section" className="mt-1.5 flex flex-wrap gap-1.5">
          {shownSections.map((name) => (
            <button
              key={name}
              type="button"
              disabled={disabled}
              aria-pressed={value.section === name}
              onClick={() => chooseSection(name)}
              className={chipClass(value.section === name)}
            >
              {name}
            </button>
          ))}
          {!showAll && (
            <button
              type="button"
              disabled={disabled}
              onClick={() => setAllShown(true)}
              className="touch-target min-h-11 rounded-md border border-dashed border-input px-3 py-2 text-sm font-medium text-muted-foreground hover:text-foreground"
            >
              More…
            </button>
          )}
        </div>
        {/* The row below holds its place whatever is chosen above: one line of chips that
            scrolls sideways, or one box, both 44 px high (AI4). */}
        {rowIsShelves ? (
          <p id={rowLabelId} className="mt-3 text-xs font-medium text-muted-foreground">
            {noun === 'side' ? 'Side' : 'Shelf'}
          </p>
        ) : (
          <label htmlFor={locationId} className="mt-3 block text-xs font-medium text-muted-foreground">
            Location
          </label>
        )}
        <div className="mt-1.5 h-11">
          {rowIsShelves ? (
            <div role="group" aria-labelledby={rowLabelId} className="flex h-11 gap-1 overflow-x-auto">
              {shelves.map((shelf) => (
                <button
                  key={shelf.shelf}
                  type="button"
                  disabled={disabled}
                  aria-label={shelfLabel(shelf)}
                  aria-pressed={value.shelf === shelf.shelf}
                  onClick={() => chooseShelf(shelf.shelf)}
                  className={`${chipClass(value.shelf === shelf.shelf)} min-w-11 px-2`}
                >
                  {shelf.shelf}
                </button>
              ))}
              <button
                type="button"
                disabled={disabled}
                aria-label={`Any ${noun}`}
                aria-pressed={!value.shelf}
                onClick={() => chooseShelf(null)}
                className={`${chipClass(!value.shelf)} min-w-11 px-2`}
              >
                Any
              </button>
            </div>
          ) : (
            <Input
              id={locationId}
              className="h-11"
              disabled={disabled}
              value={value.location ?? ''}
              // With a section chosen, the box is for detail within it: the API keeps it
              // after the section, "Garage - top row" (14 Oct).
              placeholder={value.section ? 'Anything more, e.g. top row' : 'Or type it, e.g. Front 2nd shelf'}
              onChange={(event) => set('location', event.target.value || null)}
            />
          )}
        </div>
        {placeNote !== undefined && (
          <p className="mt-1.5 min-h-4 text-xs text-muted-foreground">{placeNote}</p>
        )}
      </fieldset>

      <div>
        <button
          type="button"
          aria-expanded={moreOpen}
          aria-controls={`${ids}-more`}
          onClick={() => setMoreOpen((open) => !open)}
          className="flex min-h-14 w-full items-center gap-3 rounded-lg border border-border bg-card px-3.5 py-2.5 text-left"
        >
          <span className="min-w-0 flex-1">
            <span className="block text-sm font-semibold text-foreground">More details</span>
            <span className="block text-xs text-muted-foreground">Condition, edition, price, where bought, notes</span>
          </span>
          <ChevronDown className={`h-5 w-5 shrink-0 text-muted-foreground transition-transform ${moreOpen ? 'rotate-180' : ''}`} aria-hidden />
        </button>

        {moreOpen && (
          <div id={`${ids}-more`} className="mt-4 space-y-4">
            <div className="grid gap-4 sm:grid-cols-2">
              <Field label="Condition">
                <select
                  className={selectClass}
                  disabled={disabled}
                  value={value.condition ?? ''}
                  onChange={(event) => set('condition', (event.target.value || null) as Condition | null)}
                >
                  <option value="">Not recorded</option>
                  {CONDITIONS.map((condition) => (
                    <option key={condition.value} value={condition.value}>
                      {condition.label}
                    </option>
                  ))}
                </select>
              </Field>
              {/* Batch U2: which edition the disc is. The spec batch fills it only where the
                  disc's Blu-ray.com page is certainly this copy; anything else is typed here. */}
              <Field label="Edition">
                <Input
                  disabled={disabled}
                  maxLength={100}
                  value={value.edition ?? ''}
                  placeholder="SteelBook, Masters of Cinema…"
                  onChange={(event) => set('edition', event.target.value || null)}
                />
              </Field>
            </div>

            {/* The spreadsheet's "Sub Category": a grouping such as "Hitchcock" or a box set.
                It was labelled "Collector edition" until editions existed (Batch U2). */}
            <Field label="Sub-category">
              <Input
                disabled={disabled}
                value={value.subCategory ?? ''}
                placeholder="Hitchcock, Bond box set…"
                onChange={(event) => set('subCategory', event.target.value || null)}
              />
            </Field>

            <div className="grid gap-4 sm:grid-cols-3">
              <Field label="Price paid (£)">
                <Input
                  disabled={disabled}
                  type="number"
                  min="0"
                  step="0.01"
                  value={value.purchasePrice ?? ''}
                  onChange={(event) => set('purchasePrice', event.target.value || null)}
                />
              </Field>
              <Field label="Bought from">
                <Input
                  disabled={disabled}
                  value={value.purchaseSource ?? ''}
                  placeholder="Fopp, eBay…"
                  onChange={(event) => set('purchaseSource', event.target.value || null)}
                />
              </Field>
              <Field label="Bought on">
                <Input
                  disabled={disabled}
                  type="date"
                  // A purchase cannot be in the future; the API refuses one, and saying so
                  // here means the form does not have to be rejected to find that out.
                  max={new Date().toISOString().slice(0, 10)}
                  value={value.purchaseDate ?? ''}
                  onChange={(event) => set('purchaseDate', event.target.value || null)}
                />
              </Field>
            </div>

            <Field label="Notes">
              <textarea
                disabled={disabled}
                rows={2}
                className={`${selectClass} h-auto`}
                value={value.notes ?? ''}
                onChange={(event) => set('notes', event.target.value || null)}
              />
            </Field>

            <div className="space-y-2 rounded-lg border border-border p-3">
              <label className="flex min-h-11 items-center gap-2 text-sm text-foreground">
                <input
                  type="checkbox"
                  disabled={disabled}
                  checked={value.hasPlaybackIssues}
                  onChange={(event) => set('hasPlaybackIssues', event.target.checked)}
                  className="h-4 w-4 rounded border-input"
                />
                This disc has playback issues
              </label>
              {value.hasPlaybackIssues && (
                <Input
                  disabled={disabled}
                  value={value.playbackNotes ?? ''}
                  placeholder="Freezes about an hour in"
                  onChange={(event) => set('playbackNotes', event.target.value || null)}
                />
              )}
            </div>
          </div>
        )}
      </div>
    </div>
  )
}

/** A blank disc, for the add form and for resetting the edit form. AE1: no format until one
 *  is chosen. It was Blu-ray, which is how Contagion's 4K first saved as a Blu-ray (4 Nov). */
export const EMPTY_COPY: CollectionItemFields = {
  formats: [],
  location: null,
  section: null,
  shelf: null,
  subCategory: null,
  edition: null,
  notes: null,
  condition: null,
  hasPlaybackIssues: false,
  playbackNotes: null,
  purchasePrice: null,
  purchaseSource: null,
  purchaseDate: null,
}
