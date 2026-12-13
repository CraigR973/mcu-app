import { AlertTriangle, ArrowUpCircle, ScanBarcode } from 'lucide-react'
import { Link } from 'react-router'

import { formatLabel, type DuplicateCheck, type DuplicateReason } from '@/lib/api'

interface Props {
  duplicate: DuplicateCheck
  /** The answer so far. A separate copy until another is given, as Add has always assumed. */
  choice: DuplicateReason
  onChoose: (reason: DuplicateReason) => void
  onCancel: () => void
  pending?: boolean
}

/**
 * §3.5's question: "this is an upgrade" or "a separate copy".
 *
 * **Answering it does not save (#408).** Until 13 Dec each answer was also the save, so a
 * scanned 4K of a film owned on Blu-ray went in before its place was chosen: the prompt sits
 * above the form, and its buttons were the first thing on the screen to tap. Now the answer is
 * held, the form below takes the place, and Add saves the disc with the answer.
 *
 * `isUpgrade` is decided by the API against the same format ranking the
 * `best_format_owned` trigger enforces, so the wording here cannot disagree with what
 * the film's card will say once the disc is saved.
 */
export default function DuplicatePrompt({ duplicate, choice, onChoose, onCancel, pending }: Props) {
  const owned = formatLabel(duplicate.bestFormatOwned)
  const copies = duplicate.existingCopies.length
  const boxed = duplicate.barcodeCopy
  const upgrading = duplicate.isUpgrade && choice === 'upgrade'

  return (
    <section
      className="space-y-3 rounded-xl border border-warning/40 bg-warning/10 p-4"
      role="alert"
    >
      <div className="flex items-start gap-2">
        {duplicate.isUpgrade ? (
          <ArrowUpCircle className="mt-0.5 h-5 w-5 shrink-0 text-warning" />
        ) : (
          <AlertTriangle className="mt-0.5 h-5 w-5 shrink-0 text-warning" />
        )}
        <div>
          <h3 className="text-sm font-semibold text-foreground">
            {duplicate.isUpgrade
              ? `You already own this on ${owned}`
              : copies > 0
                ? 'This film is already in the collection'
                : 'This barcode is already in the collection'}
          </h3>
          {copies > 0 && (
            <p className="mt-0.5 text-xs text-muted-foreground">
              {copies === 1 ? 'One copy is already on a shelf.' : `${copies} copies are already on a shelf.`}
            </p>
          )}
        </div>
      </div>

      <ul className="space-y-1.5">
        {duplicate.existingCopies.map((copy) => (
          <li
            key={copy.id}
            className="flex flex-wrap items-center justify-between gap-2 rounded-lg bg-background/70 px-3 py-2 text-xs"
          >
            <span className="font-medium text-foreground">
              {copy.formats.map((format) => formatLabel(format)).join(' + ')}
            </span>
            <span className="text-muted-foreground">{copy.locationLabel}</span>
          </li>
        ))}
      </ul>

      {boxed && (
        // Batch X10 (#280): two copies of 12 Angry Men went in under one barcode on 10 Oct.
        // A box holding a 4K and a Blu-ray is one copy (#101), so say which copy has it.
        <div className="flex items-start gap-2 rounded-lg bg-background/70 px-3 py-2 text-xs">
          <ScanBarcode className="mt-0.5 h-4 w-4 shrink-0 text-warning" aria-hidden />
          <p className="min-w-0 flex-1 text-foreground">
            This barcode is already on the{' '}
            <span className="font-medium">{boxed.formats.map((format) => formatLabel(format)).join(' + ')}</span>{' '}
            copy of “{boxed.movieTitle}” ({boxed.locationLabel}). A box holding two formats is one copy: add
            the format to that copy rather than adding a separate copy.{' '}
            <Link to={`/movies/${boxed.movieId}`} className="font-medium text-primary underline-offset-2 hover:underline">
              Open that copy
            </Link>
          </p>
        </div>
      )}

      <div className="flex flex-wrap items-center gap-2">
        {/* Only an upgrade has a question to answer: anything else can only be a second box. */}
        {duplicate.isUpgrade && (
          <div role="group" aria-label="An upgrade, or a separate copy?" className="flex flex-wrap gap-2">
            <Choice pressed={choice === 'upgrade'} disabled={pending} onClick={() => onChoose('upgrade')}>
              This is an upgrade
            </Choice>
            <Choice pressed={choice !== 'upgrade'} disabled={pending} onClick={() => onChoose('another_copy')}>
              A separate copy
            </Choice>
          </div>
        )}
        <button
          type="button"
          disabled={pending}
          onClick={onCancel}
          className="min-h-11 rounded-md px-3 text-sm font-medium text-muted-foreground hover:text-foreground disabled:opacity-60"
        >
          Cancel
        </button>
      </div>

      <p className="text-xs text-muted-foreground">
        {upgrading
          ? 'Say where it lives below, then Add. Its page opens next, to list the older disc for sale.'
          : 'Say where it lives below, then Add. It goes in as a separate copy.'}
      </p>
    </section>
  )
}

function Choice({
  pressed,
  disabled,
  onClick,
  children,
}: {
  pressed: boolean
  disabled?: boolean
  onClick: () => void
  children: string
}) {
  return (
    <button
      type="button"
      aria-pressed={pressed}
      disabled={disabled}
      onClick={onClick}
      className={`min-h-11 rounded-md border px-3 text-sm font-semibold disabled:opacity-60 ${
        pressed
          ? 'border-primary bg-primary text-primary-foreground'
          : 'border-input bg-background text-foreground hover:bg-muted/50'
      }`}
    >
      {children}
    </button>
  )
}
