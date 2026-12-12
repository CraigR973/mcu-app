import { useState } from 'react'
import { useMutation } from '@tanstack/react-query'
import { Check, Loader2, RotateCcw, Search } from 'lucide-react'

import BarcodeScanner from './BarcodeScanner'
import { Poster } from '@/components/movies/Poster'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import {
  confirmBarcode,
  formatLabel,
  lookupBarcode,
  type BarcodeCandidate,
  type BarcodeLookup,
} from '@/lib/api'
import { queryErrorMessage } from '@/lib/query-state'

/** AI4 (#406): what a scan says about the box besides its film, for the form to tick. */
export interface BarcodeHint {
  formats: string[]
  /** The formats are an owned copy's: this exact barcode is already on a shelf. */
  owned: boolean
}

interface Props {
  onConfirmed: (candidate: BarcodeCandidate, barcode: string, hint: BarcodeHint) => Promise<void>
  onManualSearch: (barcode: string, hint: BarcodeHint) => void
  onBarcodeChange: (barcode: string | null) => void
  /** AI4: "Scan the barcode", or "Scan the next disc" once one is added. */
  scanLabel?: string
  /** AE1 (#356): opened from a film's "Scan its barcode", so the camera starts at once. */
  startCamera?: boolean
}

/** Only the two sources a person can act on get a word; a search's answer speaks for itself
 *  through its evidence (AI4: "eBay + TMDB" told nobody anything). */
function sourceLabel(source: BarcodeCandidate['source']): string | null {
  if (source === 'collection') return 'In your collection'
  if (source === 'cache') return 'Matched before'
  return null
}

function formatNames(codes: string[]): string[] {
  return codes.map((code) => formatLabel(code) ?? code)
}

/**
 * Phase 3.4's deliberately two-step flow: look up, then confirm.
 *
 * A candidate cannot cross this component boundary until the person presses its "Yes, this
 * is it". That structural split is the guard against a plausible wrong-edition match being
 * silently added to the catalogue.
 */
export default function BarcodeLookupPanel({
  onConfirmed,
  onManualSearch,
  onBarcodeChange,
  scanLabel = 'Scan the barcode',
  startCamera = false,
}: Props) {
  const [barcode, setBarcode] = useState<string | null>(null)
  const [resolution, setResolution] = useState<BarcodeLookup | null>(null)

  const lookup = useMutation({
    mutationFn: lookupBarcode,
    onSuccess: setResolution,
  })

  const hint: BarcodeHint = { formats: resolution?.formats ?? [], owned: resolution?.alreadyOwned ?? false }

  const confirm = useMutation({
    mutationFn: async (candidate: BarcodeCandidate) => {
      if (!barcode) throw new Error('Scan a barcode first')
      if (!candidate.movieId && !candidate.tmdbId) {
        throw new Error('Search by title so the film can be identified before adding it.')
      }
      if (candidate.source !== 'cache') {
        await confirmBarcode({
          barcode,
          title: candidate.title,
          source: candidate.source,
          movieId: candidate.movieId,
          tmdbId: candidate.tmdbId,
        })
      }
      await onConfirmed(candidate, barcode, hint)
    },
  })

  function detected(code: string) {
    setBarcode(code)
    onBarcodeChange(code)
    setResolution(null)
    confirm.reset()
    lookup.mutate(code)
  }

  function reset() {
    setBarcode(null)
    onBarcodeChange(null)
    setResolution(null)
    lookup.reset()
    confirm.reset()
  }

  const candidates = resolution?.candidates ?? []
  const formats = formatNames(resolution?.formats ?? [])

  return (
    <div className="space-y-4">
      {!barcode && (
        <BarcodeScanner onDetected={detected} disabled={lookup.isPending} startLabel={scanLabel} prominent autoStart={startCamera} />
      )}

      {barcode && (
        <div className="flex flex-wrap items-center justify-between gap-2">
          <p className="text-sm text-muted-foreground">
            Barcode <span className="font-mono font-semibold tracking-wide text-foreground">{barcode}</span>
          </p>
          <Button type="button" variant="ghost" onClick={reset} disabled={lookup.isPending || confirm.isPending}>
            <RotateCcw className="h-4 w-4" />
            Scan again
          </Button>
        </div>
      )}

      {lookup.isPending && (
        <p className="flex items-center gap-2 text-sm text-muted-foreground" aria-live="polite">
          <Loader2 className="h-4 w-4 animate-spin" />
          Looking up this barcode…
        </p>
      )}

      {lookup.isError && (
        <div className="space-y-3" role="alert">
          <p className="text-sm text-destructive">
            {queryErrorMessage(lookup.error, 'That barcode could not be looked up.')}
          </p>
          <p className="text-sm text-muted-foreground">
            Check the digits printed below the bars, then scan or enter them again.
          </p>
        </div>
      )}

      {resolution?.alreadyOwned && (
        <div className="rounded-lg border border-success/40 bg-success/10 p-3 text-sm text-foreground">
          <p className="font-medium">This exact barcode is already in the collection.</p>
          <p className="mt-1 text-muted-foreground">
            You can still add it if this is another copy or a format upgrade.
          </p>
        </div>
      )}

      {resolution && candidates.length > 0 && (
        <div className="space-y-3" aria-labelledby="barcode-candidates-heading">
          <h2 id="barcode-candidates-heading" className="section-heading">
            {candidates.length === 1 ? 'Is this the disc?' : 'Which film is the disc?'}
          </h2>
          <ul className="space-y-3">
            {candidates.map((candidate, index) => {
              const confirmable = Boolean(candidate.movieId || candidate.tmdbId)
              const key = `${candidate.source}-${candidate.tmdbId ?? candidate.movieId ?? candidate.title}-${index}`
              const label = sourceLabel(candidate.source)
              return (
                <li key={key} className="rounded-xl border border-border bg-card p-3">
                  <div className="flex items-start gap-3">
                    <Poster
                      path={candidate.posterPath}
                      title={candidate.title}
                      size="w92"
                      decorative
                      className="h-24 w-16 shrink-0 rounded-md"
                    />
                    <div className="min-w-0 flex-1 space-y-1.5">
                      {/* The title is its own element and the year follows a real space, so
                          both are read as words rather than "Midnight Ferry2009". */}
                      <p className="font-semibold text-foreground">
                        <span>{candidate.title}</span>
                        {candidate.year && (
                          <>
                            {' '}
                            <span className="ml-1 text-sm font-normal text-muted-foreground">{candidate.year}</span>
                          </>
                        )}
                      </p>
                      {(label || formats.length > 0) && (
                        <div className="flex flex-wrap gap-1.5">
                          {label && <Badge tone={candidate.source === 'collection' ? 'success' : 'neutral'}>{label}</Badge>}
                          {formats.map((name) => (
                            <Badge key={name}>{name}</Badge>
                          ))}
                        </div>
                      )}
                      {candidate.evidence && <p className="text-xs text-muted-foreground">{candidate.evidence}</p>}
                    </div>
                  </div>
                  <Button
                    type="button"
                    className="mt-3 h-12 w-full"
                    onClick={() => confirm.mutate(candidate)}
                    disabled={!confirmable || confirm.isPending}
                  >
                    {confirm.isPending && confirm.variables === candidate ? (
                      <Loader2 className="h-4 w-4 animate-spin" />
                    ) : (
                      <Check className="h-4 w-4" />
                    )}
                    Yes, this is it
                  </Button>
                  {!confirmable && (
                    <p className="mt-2 text-xs text-muted-foreground">
                      This old cached answer needs a title search before it can be added.
                    </p>
                  )}
                </li>
              )
            })}
          </ul>
          <Button type="button" variant="outline" className="h-12 w-full" onClick={() => onManualSearch(resolution.barcode, hint)}>
            <Search className="h-4 w-4" />
            {candidates.length === 1 ? 'No, search by title' : 'None of these, search by title'}
          </Button>
        </div>
      )}

      {resolution && candidates.length === 0 && (
        <div className="space-y-3 rounded-lg border border-border bg-muted/20 p-4">
          <div>
            <p className="font-medium text-foreground">No film matched this barcode.</p>
            <p className="mt-1 text-sm text-muted-foreground">
              The code is valid, but no shop listing or earlier scan names its film.
            </p>
          </div>
          <Button type="button" className="w-full" onClick={() => onManualSearch(resolution.barcode, hint)}>
            <Search className="h-4 w-4" />
            Search by title
          </Button>
        </div>
      )}

      {confirm.isError && (
        <p role="alert" className="text-sm text-destructive">
          {queryErrorMessage(confirm.error, 'That match could not be confirmed.')}
        </p>
      )}
    </div>
  )
}
